"""pynput-backed system input adapter with screen-layout safety checks."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from taploom.core.models import ClickAction, ScreenRect, is_point_on_screens

logger = logging.getLogger(__name__)


class ScreenLayout:
    """Thread-safe snapshot of the current virtual desktop screens."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._screens: tuple[ScreenRect, ...] = ()

    def update(self, screens: tuple[ScreenRect, ...]) -> None:
        with self._lock:
            self._screens = screens

    def contains(self, x: int, y: int) -> bool:
        with self._lock:
            screens = self._screens
        return is_point_on_screens(x, y, screens)


class PynputInputBackend:
    def __init__(self, screen_layout: ScreenLayout) -> None:
        try:
            from pynput.mouse import Button, Controller
        except Exception as exc:  # Backend initialization is platform/permission dependent.
            logger.error("Mouse input backend unavailable (%s)", type(exc).__name__)
            raise RuntimeError("Mouse input is unavailable on this system") from exc
        self._button_type = Button
        self._controller = Controller()
        self._screen_layout = screen_layout

    def click(self, button: str, click_kind: str) -> None:
        mapped = getattr(self._button_type, button, None)
        if mapped is None or click_kind not in ("single", "double"):
            raise ValueError("Unsupported click action")
        self._controller.click(mapped, count=2 if click_kind == "double" else 1)

    def click_at(self, action: ClickAction) -> bool:
        if not self._screen_layout.contains(action.x, action.y):
            return False
        self._controller.position = (action.x, action.y)
        self.click(action.button.value, action.click_kind.value)
        return True


class PynputRecorderFactory:
    """Lazy listener factory so importing Taploom core never needs pynput."""

    def __call__(self, *, on_click: Callable[..., None]):
        try:
            from pynput import mouse
        except Exception as exc:
            logger.error("Mouse recorder unavailable (%s)", type(exc).__name__)
            raise RuntimeError("Mouse recording is unavailable on this system") from exc
        return mouse.Listener(on_click=on_click)
