"""Click recording logic with an injectable mouse listener factory."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from taploom.core.models import ClickAction, ClickKind, MouseButton


class ClickRecorder:
    def __init__(
        self,
        listener_factory: Callable[..., Any],
        ignore_point: Callable[[int, int], bool] | None = None,
    ) -> None:
        self._listener_factory = listener_factory
        self._ignore_point = ignore_point or (lambda _x, _y: False)
        self._listener: Any | None = None
        self._actions: list[ClickAction] = []
        self._last_click_at: float | None = None
        self._recording = False

    @property
    def is_recording(self) -> bool:
        return self._recording

    def start(self) -> None:
        if self._recording:
            raise RuntimeError("recording is already active")
        self._actions = []
        self._last_click_at = None
        self._recording = True
        try:
            self._listener = self._listener_factory(on_click=self._on_click)
            self._listener.start()
        except Exception:
            self._recording = False
            self._listener = None
            raise

    def _on_click(self, x: int, y: int, button: Any, pressed: bool) -> None:
        if not pressed or not self._recording or self._ignore_point(int(x), int(y)):
            return
        button_name = getattr(button, "name", str(button).split(".")[-1]).lower()
        try:
            mapped_button = MouseButton(button_name)
        except ValueError:
            return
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

    def stop(self) -> tuple[ClickAction, ...]:
        self._recording = False
        listener, self._listener = self._listener, None
        if listener is not None:
            listener.stop()
            listener.join(timeout=1.0)
        return tuple(self._actions)
