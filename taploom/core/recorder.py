"""Bounded click recording logic with an injectable listener factory."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from taploom.core.models import (
    MAX_SCENARIO_STEPS,
    ClickAction,
    ClickKind,
    MouseButton,
)

logger = logging.getLogger(__name__)


class ClickRecorder:
    def __init__(
        self,
        listener_factory: Callable[..., Any],
        ignore_point: Callable[[int, int], bool] | None = None,
    ) -> None:
        self._listener_factory = listener_factory
        self._ignore_point = ignore_point or (lambda _x, _y: False)
        self._listener: Any | None = None
        self._lock = threading.RLock()
        self._actions: list[ClickAction] = []
        self._last_click_at: float | None = None
        self._recording = False
        self._limit_reached = False

    @property
    def is_recording(self) -> bool:
        with self._lock:
            return self._recording

    @property
    def limit_reached(self) -> bool:
        with self._lock:
            return self._limit_reached

    def start(self) -> None:
        # Keep listener creation/start atomic with respect to stop(). The callback
        # may begin immediately, so an RLock also permits synchronous test listeners.
        with self._lock:
            if self._recording:
                raise RuntimeError("recording is already active")
            self._actions = []
            self._last_click_at = None
            self._limit_reached = False
            self._recording = True
            try:
                listener = self._listener_factory(on_click=self._on_click)
                self._listener = listener
                listener.start()
            except Exception:
                self._recording = False
                self._listener = None
                raise

    def _on_click(self, x: int, y: int, button: Any, pressed: bool) -> bool | None:
        with self._lock:
            if not pressed or not self._recording or self._limit_reached:
                return None
            try:
                if self._ignore_point(int(x), int(y)):
                    return None
            except Exception as exc:
                logger.warning("Could not check recorder exclusion area (%s)", type(exc).__name__)
                return None

            button_name = getattr(button, "name", str(button).split(".")[-1]).lower()
            try:
                mapped_button = MouseButton(button_name)
            except ValueError:
                return None
            now = time.monotonic()
            delay = 0 if self._last_click_at is None else round((now - self._last_click_at) * 1000)
            delay = min(60_000, max(0, delay))
            action = ClickAction(
                x=int(x),
                y=int(y),
                button=mapped_button,
                click_kind=ClickKind.SINGLE,
                delay_ms=delay,
            )
            action.validate()
            self._actions.append(action)
            self._last_click_at = now
            if len(self._actions) >= MAX_SCENARIO_STEPS:
                self._limit_reached = True
        return None

    def stop(self) -> tuple[ClickAction, ...]:
        with self._lock:
            self._recording = False
            listener, self._listener = self._listener, None
        if listener is not None:
            try:
                listener.stop()
            except Exception as exc:
                logger.warning("Could not stop mouse recorder (%s)", type(exc).__name__)
            try:
                listener.join(timeout=1.0)
            except Exception as exc:
                logger.warning("Could not join mouse recorder (%s)", type(exc).__name__)
        with self._lock:
            return tuple(self._actions)
