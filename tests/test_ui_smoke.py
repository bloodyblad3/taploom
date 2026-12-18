from __future__ import annotations

import importlib
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

qt_widgets = pytest.importorskip("PySide6.QtWidgets")
QApplication = qt_widgets.QApplication
ConfigStore = importlib.import_module("taploom.core.config").ConfigStore
ClickSettings = importlib.import_module("taploom.core.models").ClickSettings
RunState = importlib.import_module("taploom.core.models").RunState
ScenarioStore = importlib.import_module("taploom.core.scenarios").ScenarioStore
MainWindow = importlib.import_module("taploom.ui.main_window").MainWindow


class FakeInputBackend:
    def __init__(self):
        self.clicks = []
        self.positions = []

    def click(self, button, click_kind):
        self.clicks.append((button, click_kind))

    def click_at(self, action):
        self.positions.append(action)
        return True


class FakeHotkeyManager:
    def __init__(self):
        self.registration = None
        self.stopped = False

    def start(self, start_stop, emergency_stop, on_toggle, on_emergency):
        self.registration = (start_stop, emergency_stop, on_toggle, on_emergency)
        self.stopped = False

    def stop(self):
        self.stopped = True


class FakeListener:
    def __init__(self, on_click):
        self.on_click = on_click

    def start(self):
        return None

    def stop(self):
        return None

    def join(self, timeout=None):
        return None


def get_application():
    return QApplication.instance() or QApplication(["Taploom-tests"])


def build_window(tmp_path):
    app = get_application()
    backend = FakeInputBackend()
    hotkeys = FakeHotkeyManager()
    window = MainWindow(
        config_store=ConfigStore(tmp_path / "config" / "settings.json"),
        scenario_store=ScenarioStore(tmp_path / "data" / "scenarios"),
        input_backend=backend,
        hotkey_manager=hotkeys,
        recorder_listener_factory=lambda **kwargs: FakeListener(kwargs["on_click"]),
    )
    return app, window, backend, hotkeys


def test_window_constructs_ready_without_starting_automation(tmp_path) -> None:
    app, window, backend, hotkeys = build_window(tmp_path)
    assert window.engine.state == RunState.READY
    assert window.status_label.text() == "Готово"
    assert backend.clicks == []
    assert backend.positions == []
    assert hotkeys.registration is not None
    assert window.start_button.isEnabled()
    assert window.stop_button.isEnabled() is False
    window.close()
    app.processEvents()
    assert hotkeys.stopped


def test_language_and_zoom_changes_are_persisted(tmp_path) -> None:
    app, window, _backend, _hotkeys = build_window(tmp_path)
    window.language_combo.setCurrentIndex(window.language_combo.findData("en"))
    window.zoom_combo.setCurrentIndex(window.zoom_combo.findData(125))
    window.close()
    app.processEvents()

    config = ConfigStore(tmp_path / "config" / "settings.json").load()
    assert config.language == "en"
    assert config.zoom_percent == 125


def test_running_indicator_remains_visible_when_paused(tmp_path) -> None:
    app, window, _backend, _hotkeys = build_window(tmp_path)
    window._apply_status(RunState.RUNNING, None)
    app.processEvents()
    assert window._pill.isVisible()
    assert not window.interval_spin.isEnabled()
    assert not window.emergency_hotkey_edit.isEnabled()

    window._apply_status(RunState.PAUSED, None)
    app.processEvents()
    assert window._pill.isVisible()

    window._apply_status(RunState.READY, None)
    app.processEvents()
    assert not window._pill.isVisible()
    assert window.interval_spin.isEnabled()
    window.close()
    app.processEvents()


def wait_for(predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        get_application().processEvents()
        if predicate():
            return True
        time.sleep(0.005)
    return predicate()


def test_global_toggle_and_emergency_hotkeys_drive_fake_backend(tmp_path) -> None:
    app, window, backend, hotkeys = build_window(tmp_path)
    window.interval_spin.setValue(25)
    window.repeats_spin.setValue(2)

    on_toggle = hotkeys.registration[2]
    on_emergency = hotkeys.registration[3]
    on_toggle()
    assert wait_for(lambda: window.engine.state == RunState.COMPLETED)
    assert len(backend.clicks) == 2

    window.infinite_check.setChecked(True)
    window.engine.start_clicking(ClickSettings(interval_ms=25, repeats=1, infinite=True))
    assert wait_for(lambda: len(backend.clicks) >= 3)
    on_emergency()
    assert wait_for(lambda: window.engine.state == RunState.READY)
    window.close()
    app.processEvents()


def test_scenario_selection_cannot_replay_a_stale_loaded_scenario(tmp_path) -> None:
    from taploom.core.models import ClickAction, Scenario

    app, window, _backend, _hotkeys = build_window(tmp_path)
    identifier = window.scenario_store.save(Scenario("Example", (ClickAction(1, 2),)))
    window._refresh_scenarios(select_id=identifier)
    window._load_selected_scenario()
    assert window._loaded_scenario is not None

    window.scenario_combo.setCurrentIndex(0)
    window._load_selected_scenario()

    assert window._loaded_scenario is None
    assert not window.play_button.isEnabled()
    window.close()
    app.processEvents()


def test_scenario_actions_remain_disabled_without_selection_after_run(tmp_path) -> None:
    from taploom.core.models import RunState

    app, window, _backend, _hotkeys = build_window(tmp_path)
    window._apply_status(RunState.RUNNING, None)
    window._apply_status(RunState.COMPLETED, None)

    assert not window.load_button.isEnabled()
    assert not window.play_button.isEnabled()
    assert not window.rename_button.isEnabled()
    assert not window.delete_button.isEnabled()
    assert not window.save_sequence_button.isEnabled()
    window.close()
    app.processEvents()


def test_repeat_count_remains_disabled_in_infinite_mode_after_run(tmp_path) -> None:
    app, window, _backend, _hotkeys = build_window(tmp_path)
    window.infinite_check.setChecked(True)
    assert not window.repeats_spin.isEnabled()

    window._apply_status(RunState.RUNNING, None)
    window._apply_status(RunState.COMPLETED, None)

    assert window.infinite_check.isChecked()
    assert not window.repeats_spin.isEnabled()
    window.close()
    app.processEvents()
