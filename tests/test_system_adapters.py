from __future__ import annotations

import sys
from enum import Enum
from types import ModuleType

from taploom.core.models import ClickAction, MouseButton, ScreenRect
from taploom.system.input_backend import PynputInputBackend, ScreenLayout


class FakeButton(Enum):
    left = "left"
    right = "right"
    middle = "middle"


class FakeController:
    def __init__(self):
        self.position = (0, 0)
        self.clicks = []

    def click(self, button, count=1):
        self.clicks.append((button, count, self.position))


def install_fake_mouse(monkeypatch):
    pynput = ModuleType("pynput")
    mouse = ModuleType("pynput.mouse")
    mouse.Button = FakeButton
    controller = FakeController()

    def make_controller():
        return controller

    mouse.Controller = make_controller
    pynput.mouse = mouse
    monkeypatch.setitem(sys.modules, "pynput", pynput)
    monkeypatch.setitem(sys.modules, "pynput.mouse", mouse)
    return controller


def test_screen_layout_supports_negative_origin_and_updates() -> None:
    layout = ScreenLayout()
    layout.update((ScreenRect(-1920, 0, 1920, 1080), ScreenRect(0, 0, 1920, 1080)))
    assert layout.contains(-10, 200)
    assert layout.contains(100, 200)
    assert not layout.contains(1920, 1080)
    layout.update((ScreenRect(0, 0, 1280, 720),))
    assert not layout.contains(-10, 200)
    assert layout.contains(1279, 719)


def test_input_backend_clicks_only_points_on_current_screens(monkeypatch) -> None:
    controller = install_fake_mouse(monkeypatch)
    layout = ScreenLayout()
    layout.update((ScreenRect(-100, 0, 200, 100),))
    backend = PynputInputBackend(layout)

    assert backend.click_at(ClickAction(-10, 20, MouseButton.RIGHT))
    assert controller.clicks == [(FakeButton.right, 1, (-10, 20))]
    assert not backend.click_at(ClickAction(500, 500))
    assert len(controller.clicks) == 1
