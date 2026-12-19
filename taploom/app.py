"""Application entry point and frozen-executable smoke test."""

from __future__ import annotations

import importlib
import logging
import os
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtWidgets import QApplication

from taploom.core.config import ConfigStore
from taploom.core.hotkeys import validate_hotkey_pair
from taploom.core.models import ClickAction
from taploom.core.paths import ensure_private_directory, log_dir
from taploom.core.scenarios import ScenarioStore
from taploom.ui.main_window import MainWindow


class _SmokeInputBackend:
    def click(self, button: str, click_kind: str) -> None:
        return None

    def click_at(self, action: ClickAction) -> bool:
        return True


class _SmokeHotkeyManager:
    def start(self, start_stop, emergency_stop, on_toggle, on_emergency) -> None:
        validate_hotkey_pair(start_stop, emergency_stop)

    def stop(self) -> None:
        return None


class _SmokeRecorderFactory:
    def __call__(self, *, on_click):
        raise RuntimeError("The smoke test does not start a global recording listener")


def configure_logging() -> None:
    log_path = log_dir()
    try:
        ensure_private_directory(log_path)
        handler: logging.Handler = RotatingFileHandler(
            log_path / "taploom.log",
            maxBytes=256_000,
            backupCount=2,
            encoding="utf-8",
        )
    except OSError:
        handler = logging.NullHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()
    root.addHandler(handler)


def _run_frozen_smoke_test(app: QApplication, *, show_window: bool = False) -> int:
    """Construct and close the real UI with fake OS adapters and temporary storage."""
    if getattr(sys, "frozen", False) and sys.platform == "win32":
        # pynput loads its platform backend dynamically; verify these imports
        # without starting any global keyboard or mouse hooks.
        for module_name in (
            "pynput.keyboard._win32",
            "pynput.mouse._win32",
            "pynput._util.win32",
            "pynput._util.win32_vks",
        ):
            importlib.import_module(module_name)
    with tempfile.TemporaryDirectory(prefix="taploom-smoke-") as temp:
        root = Path(temp)
        window = MainWindow(
            config_store=ConfigStore(root / "config" / "settings.json"),
            scenario_store=ScenarioStore(root / "data" / "scenarios"),
            input_backend=_SmokeInputBackend(),
            hotkey_manager=_SmokeHotkeyManager(),
            recorder_listener_factory=_SmokeRecorderFactory(),
        )
        if window.engine.state.value != "ready":
            window.close()
            return 2
        if not window.start_button.isEnabled() or window.stop_button.isEnabled():
            window.close()
            return 3
        if show_window:
            window.show()
            app.processEvents()
            if not window.isVisible():
                window.close()
                return 4
        window.close()
        app.processEvents()
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv if argv is None else argv)
    smoke_test = "--smoke-test" in arguments
    startup_benchmark = "--startup-benchmark" in arguments
    native_ui_smoke_test = "--native-ui-smoke-test" in arguments
    if native_ui_smoke_test:
        # Exercise the real Windows platform plugin instead of Qt's offscreen backend.
        os.environ.pop("QT_QPA_PLATFORM", None)
    elif smoke_test or startup_benchmark:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    configure_logging()
    app = QApplication([arguments[0] if arguments else "Taploom"])
    app.setApplicationName("Taploom")
    app.setOrganizationName("Taploom")
    app.setStyle("Fusion")
    if smoke_test or startup_benchmark or native_ui_smoke_test:
        return _run_frozen_smoke_test(
            app,
            show_window=startup_benchmark or native_ui_smoke_test,
        )
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
