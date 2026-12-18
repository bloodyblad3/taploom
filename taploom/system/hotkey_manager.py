"""Thin global-hotkey adapter with safe, transactional reconfiguration."""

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
        """Register a replacement listener without losing the previous one on failure."""
        start_key, emergency_key = validate_hotkey_pair(start_stop, emergency_stop)

        replacement: Any | None = None
        try:
            from pynput.keyboard import GlobalHotKeys

            replacement = GlobalHotKeys(
                {start_key: on_toggle, emergency_key: on_emergency}
            )
            replacement.start()
        except Exception as exc:
            self._stop_listener(replacement)
            logger.error("Global hotkeys unavailable (%s)", type(exc).__name__)
            raise RuntimeError("Global hotkeys are unavailable. Check OS permissions.") from exc

        previous, self._listener = self._listener, replacement
        self._stop_listener(previous)

    def stop(self) -> None:
        listener, self._listener = self._listener, None
        self._stop_listener(listener)

    @staticmethod
    def _stop_listener(listener: Any | None) -> None:
        if listener is None:
            return
        try:
            listener.stop()
            listener.join(timeout=1.0)
        except Exception as exc:
            logger.warning("Could not stop global hotkey listener (%s)", type(exc).__name__)
