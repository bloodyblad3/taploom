"""Thin global-hotkey adapter; parsing and validation stay in core."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from taploom.core.hotkeys import validate_hotkey_pair

logger = logging.getLogger(__name__)


class GlobalHotkeyManager:
    def __init__(self) -> None:
        self._listener: Any | None = None

    def start(
        self,
        start_stop: str,
        emergency_stop: str,
        on_toggle: Callable[[], None],
        on_emergency: Callable[[], None],
    ) -> None:
        self.stop()
        start_key, emergency_key = validate_hotkey_pair(start_stop, emergency_stop)
        try:
            from pynput.keyboard import GlobalHotKeys

            self._listener = GlobalHotKeys({start_key: on_toggle, emergency_key: on_emergency})
            self._listener.start()
        except Exception as exc:
            self._listener = None
            logger.error("Global hotkeys unavailable (%s)", type(exc).__name__)
            raise RuntimeError("Global hotkeys are unavailable. Check OS permissions.") from exc

    def stop(self) -> None:
        listener, self._listener = self._listener, None
        if listener is not None:
            try:
                listener.stop()
                listener.join(timeout=1.0)
            except Exception as exc:
                logger.warning("Could not stop global hotkey listener (%s)", type(exc).__name__)
