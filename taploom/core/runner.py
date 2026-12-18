"""Threaded execution engine. It never imports GUI or OS input packages."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable, Sequence
from typing import Protocol

from taploom.core.models import ClickAction, ClickSettings, RunState

logger = logging.getLogger(__name__)


class InputBackend(Protocol):
    def click(self, button: str, click_kind: str) -> None: ...

    def click_at(self, action: ClickAction) -> bool:
        """Click at a point, returning False when the point is no longer on a screen."""
        ...


StateCallback = Callable[[RunState, str | None], None]


class ExecutionEngine:
    """Run clicks on a daemon worker with cooperative pause and immediate stop."""

    def __init__(
        self,
        backend: InputBackend,
        on_state: StateCallback | None = None,
        on_progress: Callable[[int, int | None], None] | None = None,
    ) -> None:
        self._backend = backend
        self._on_state = on_state or (lambda _state, _message=None: None)
        self._on_progress = on_progress or (lambda _done, _total: None)
        self._stop = threading.Event()
        self._pause = threading.Event()
        self._wake = threading.Event()
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None
        self._state = RunState.READY
        self._completed = 0
        self._skipped = 0
        self._total: int | None = None

    @property
    def state(self) -> RunState:
        with self._lock:
            return self._state

    @property
    def is_active(self) -> bool:
        return self.state in (RunState.RUNNING, RunState.PAUSED)

    @property
    def progress(self) -> tuple[int, int | None]:
        with self._lock:
            return self._completed, self._total

    @property
    def skipped_count(self) -> int:
        with self._lock:
            return self._skipped

    def start_clicking(self, settings: ClickSettings) -> None:
        settings.validate()
        total = None if settings.infinite else settings.repeats
        self._launch(lambda: self._click_loop(settings), total)

    def start_scenario(self, actions: Sequence[ClickAction], repeats: int = 1) -> None:
        if not actions:
            raise ValueError("scenario has no actions")
        valid_repeats = isinstance(repeats, int) and not isinstance(repeats, bool)
        if not valid_repeats or not 1 <= repeats <= 10_000:
            raise ValueError("scenario repeats must be between 1 and 10000")
        if len(actions) * repeats > 100_000:
            raise ValueError("scenario playback cannot exceed 100000 actions per run")
        for action in actions:
            action.validate()
        self._launch(lambda: self._scenario_loop(tuple(actions), repeats), len(actions) * repeats)

    def _launch(self, target: Callable[[], None], total: int | None) -> None:
        with self._lock:
            previous = self._thread
        previous_finished = self.state not in (RunState.RUNNING, RunState.PAUSED)
        if previous is not None and previous.is_alive() and previous_finished:
            previous.join(timeout=0.25)
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("automation is already active")
            self._stop.clear()
            self._pause.clear()
            self._wake.clear()
            self._completed = 0
            self._skipped = 0
            self._total = total
            self._state = RunState.RUNNING
            self._thread = threading.Thread(
                target=self._run_guarded,
                args=(target,),
                name="taploom-runner",
                daemon=True,
            )
            thread = self._thread
        self._on_state(RunState.RUNNING, None)
        thread.start()

    def _run_guarded(self, target: Callable[[], None]) -> None:
        try:
            target()
            if self._stop.is_set():
                self._set_state(RunState.READY, None)
            else:
                self._set_state(RunState.COMPLETED, None)
        except Exception as exc:  # Keep exception details out of logs and user-visible text.
            logger.error("Automation failed (%s)", type(exc).__name__)
            self._set_state(
                RunState.ERROR,
                "Input operation failed. Check permissions and the log.",
            )

    def _click_loop(self, settings: ClickSettings) -> None:
        done = 0
        while settings.infinite or done < settings.repeats:
            if not self._wait_until_running():
                return
            self._backend.click(settings.button.value, settings.click_kind.value)
            done += 1
            self._set_progress(done, None if settings.infinite else settings.repeats)
            if not settings.infinite and done >= settings.repeats:
                return
            if not self._controlled_wait(settings.interval_ms / 1000):
                return

    def _scenario_loop(self, actions: tuple[ClickAction, ...], repeats: int) -> None:
        total = len(actions) * repeats
        done = 0
        for _ in range(repeats):
            for action in actions:
                if not self._controlled_wait(action.delay_ms / 1000):
                    return
                if not self._wait_until_running():
                    return
                if not self._backend.click_at(action):
                    with self._lock:
                        self._skipped += 1
                    logger.warning("Skipped an action outside the current display layout")
                done += 1
                self._set_progress(done, total)

    def _wait_until_running(self) -> bool:
        return self._controlled_wait(0)

    def _controlled_wait(self, seconds: float) -> bool:
        remaining = max(0.0, seconds)
        paused_reported = False
        last = time.monotonic()
        while True:
            if self._stop.is_set():
                return False
            if self._pause.is_set():
                if not paused_reported:
                    self._set_state(RunState.PAUSED, None)
                    paused_reported = True
                self._wake.wait(0.05)
                self._wake.clear()
                last = time.monotonic()
                continue
            if paused_reported:
                self._set_state(RunState.RUNNING, None)
                paused_reported = False
                last = time.monotonic()
            if remaining <= 0:
                return True
            self._wake.wait(min(remaining, 0.05))
            self._wake.clear()
            now = time.monotonic()
            if not self._pause.is_set():
                remaining -= max(0.0, now - last)
            last = now

    def pause(self) -> None:
        with self._lock:
            if self._state != RunState.RUNNING:
                return
            self._pause.set()
            self._state = RunState.PAUSED
        self._wake.set()
        self._on_state(RunState.PAUSED, None)

    def resume(self) -> None:
        with self._lock:
            if self._state != RunState.PAUSED:
                return
            self._pause.clear()
            self._state = RunState.RUNNING
        self._wake.set()
        self._on_state(RunState.RUNNING, None)

    def stop(self) -> None:
        with self._lock:
            if self._state not in (RunState.RUNNING, RunState.PAUSED):
                return
            self._stop.set()
            self._pause.clear()
        self._wake.set()

    def shutdown(self, timeout: float = 2.0) -> None:
        self.stop()
        with self._lock:
            thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(0.0, timeout))

    def _set_progress(self, done: int, total: int | None) -> None:
        with self._lock:
            self._completed = done
            self._total = total
        self._on_progress(done, total)

    def _set_state(self, state: RunState, message: str | None) -> None:
        with self._lock:
            if self._state == state and message is None:
                return
            self._state = state
        self._on_state(state, message)
