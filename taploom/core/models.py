"""Validated data models shared by the UI, runner, and persistence layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

MIN_INTERVAL_MS = 25
MAX_INTERVAL_MS = 60_000
MAX_REPEATS = 1_000_000
MAX_SCENARIO_STEPS = 10_000
SCENARIO_VERSION = 1


class MouseButton(str, Enum):
    LEFT = "left"
    RIGHT = "right"
    MIDDLE = "middle"


class ClickKind(str, Enum):
    SINGLE = "single"
    DOUBLE = "double"


class RunState(str, Enum):
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ClickSettings:
    interval_ms: int = 250
    repeats: int = 10
    infinite: bool = False
    button: MouseButton = MouseButton.LEFT
    click_kind: ClickKind = ClickKind.SINGLE

    def validate(self) -> None:
        if not isinstance(self.infinite, bool):
            raise ValueError("infinite must be a boolean")
        valid_type = isinstance(self.interval_ms, int) and not isinstance(self.interval_ms, bool)
        if not valid_type or not MIN_INTERVAL_MS <= self.interval_ms <= MAX_INTERVAL_MS:
            raise ValueError(f"interval_ms must be between {MIN_INTERVAL_MS} and {MAX_INTERVAL_MS}")
        valid_type = isinstance(self.repeats, int) and not isinstance(self.repeats, bool)
        if not valid_type or not 1 <= self.repeats <= MAX_REPEATS:
            raise ValueError(f"repeats must be between 1 and {MAX_REPEATS}")
        if not isinstance(self.button, MouseButton):
            raise ValueError("button is not supported")
        if not isinstance(self.click_kind, ClickKind):
            raise ValueError("click_kind is not supported")


@dataclass(frozen=True, slots=True)
class ClickAction:
    x: int
    y: int
    button: MouseButton = MouseButton.LEFT
    click_kind: ClickKind = ClickKind.SINGLE
    delay_ms: int = 0

    def validate(self) -> None:
        for label, value in (("x", self.x), ("y", self.y)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{label} must be an integer")
            if not -(2**31) <= value < 2**31:
                raise ValueError(f"{label} is outside the supported coordinate range")
        if not isinstance(self.button, MouseButton):
            raise ValueError("button is not supported")
        if not isinstance(self.click_kind, ClickKind):
            raise ValueError("click_kind is not supported")
        valid_type = isinstance(self.delay_ms, int) and not isinstance(self.delay_ms, bool)
        if not valid_type or not 0 <= self.delay_ms <= MAX_INTERVAL_MS:
            raise ValueError("delay_ms must be between 0 and 60000")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ClickAction:
        if not isinstance(data, dict):
            raise ValueError("scenario action must be an object")
        try:
            action = cls(
                x=data["x"],
                y=data["y"],
                button=MouseButton(data.get("button", MouseButton.LEFT.value)),
                click_kind=ClickKind(data.get("click_kind", ClickKind.SINGLE.value)),
                delay_ms=data.get("delay_ms", 0),
            )
        except KeyError as exc:
            raise ValueError("scenario action is missing a required field") from exc
        action.validate()
        return action

    def to_dict(self) -> dict[str, Any]:
        return {
            "x": self.x,
            "y": self.y,
            "button": self.button.value,
            "click_kind": self.click_kind.value,
            "delay_ms": self.delay_ms,
        }


@dataclass(frozen=True, slots=True)
class Scenario:
    name: str
    actions: tuple[ClickAction, ...] = field(default_factory=tuple)
    version: int = SCENARIO_VERSION

    def validate(self) -> None:
        if not isinstance(self.name, str):
            raise ValueError("scenario name must be text")
        cleaned = self.name.strip()
        if not cleaned or len(cleaned) > 80:
            raise ValueError("scenario name must contain 1 to 80 characters")
        if isinstance(self.version, bool) or self.version != SCENARIO_VERSION:
            raise ValueError("unsupported scenario version")
        if not self.actions:
            raise ValueError("scenario must contain at least one action")
        if len(self.actions) > MAX_SCENARIO_STEPS:
            raise ValueError(f"scenario cannot exceed {MAX_SCENARIO_STEPS} actions")
        for action in self.actions:
            action.validate()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scenario:
        if not isinstance(data, dict):
            raise ValueError("scenario document must be an object")
        raw_actions = data.get("actions")
        if not isinstance(raw_actions, list):
            raise ValueError("scenario actions must be a list")
        scenario = cls(
            name=data.get("name", ""),
            actions=tuple(ClickAction.from_dict(item) for item in raw_actions),
            version=data.get("version", SCENARIO_VERSION),
        )
        scenario.validate()
        return scenario

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "name": self.name,
            "actions": [action.to_dict() for action in self.actions],
        }


@dataclass(frozen=True, slots=True)
class ScreenRect:
    x: int
    y: int
    width: int
    height: int

    def contains(self, x: int, y: int) -> bool:
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height


def is_point_on_screens(x: int, y: int, screens: tuple[ScreenRect, ...]) -> bool:
    """Return whether a global desktop point belongs to any current screen."""
    return any(screen.contains(x, y) for screen in screens)
