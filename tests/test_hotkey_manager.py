from __future__ import annotations

import sys
from types import ModuleType

import pytest

from taploom.system.hotkey_manager import GlobalHotkeyManager


class FakeListener:
    def __init__(self, mapping):
        self.mapping = mapping
        self.started = False
        self.stopped = False
        self.joined = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def join(self, timeout=None):
        self.joined = True


def install_fake_pynput(monkeypatch, factory):
    pynput = ModuleType("pynput")
    keyboard = ModuleType("pynput.keyboard")
    keyboard.GlobalHotKeys = factory
    pynput.keyboard = keyboard
    monkeypatch.setitem(sys.modules, "pynput", pynput)
    monkeypatch.setitem(sys.modules, "pynput.keyboard", keyboard)


def test_reconfiguration_starts_replacement_before_stopping_previous(monkeypatch) -> None:
    listeners = []

    def factory(mapping):
        listener = FakeListener(mapping)
        listeners.append(listener)
        return listener

    install_fake_pynput(monkeypatch, factory)
    manager = GlobalHotkeyManager()

    def callback() -> None:
        return None

    manager.start("ctrl+alt+space", "ctrl+alt+esc", callback, callback)
    first = manager._listener
    manager.start("ctrl+shift+f10", "ctrl+shift+f11", callback, callback)

    assert len(listeners) == 2
    assert listeners[1].started
    assert first.stopped and first.joined
    assert manager._listener is listeners[1]
    assert set(listeners[1].mapping) == {"<ctrl>+<shift>+<f10>", "<ctrl>+<shift>+<f11>"}
    manager.stop()
    assert listeners[1].stopped


def test_invalid_reconfiguration_keeps_previous_listener_active(monkeypatch) -> None:
    listeners = []

    def factory(mapping):
        listener = FakeListener(mapping)
        listeners.append(listener)
        return listener

    install_fake_pynput(monkeypatch, factory)
    manager = GlobalHotkeyManager()

    def callback() -> None:
        return None

    manager.start("ctrl+alt+space", "ctrl+alt+esc", callback, callback)
    previous = manager._listener

    with pytest.raises(ValueError):
        manager.start("ctrl+alt+x", "ctrl+alt+x", callback, callback)

    assert manager._listener is previous
    assert previous.started
    assert not previous.stopped


def test_listener_start_failure_keeps_previous_listener_active(monkeypatch) -> None:
    listeners = []

    def factory(mapping):
        listener = FakeListener(mapping)
        if listeners:
            def fail_start():
                raise OSError("permission denied")

            listener.start = fail_start
        listeners.append(listener)
        return listener

    install_fake_pynput(monkeypatch, factory)
    manager = GlobalHotkeyManager()

    def callback() -> None:
        return None

    manager.start("ctrl+alt+space", "ctrl+alt+esc", callback, callback)
    previous = manager._listener

    with pytest.raises(RuntimeError):
        manager.start("ctrl+shift+f10", "ctrl+shift+f11", callback, callback)

    assert manager._listener is previous
    assert not previous.stopped
