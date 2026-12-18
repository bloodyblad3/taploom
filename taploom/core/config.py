"""Small, privacy-conscious local preferences store."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from taploom.core.hotkeys import validate_hotkey_pair
from taploom.core.models import ClickKind, ClickSettings, MouseButton
from taploom.core.paths import atomic_write_private_text, config_dir


@dataclass(frozen=True, slots=True)
class AppConfig:
    language: str = "ru"
    zoom_percent: int = 100
    interval_ms: int = 250
    repeats: int = 10
    infinite: bool = False
    button: str = "left"
    click_kind: str = "single"
    start_stop_hotkey: str = "ctrl+alt+space"
    emergency_stop_hotkey: str = "ctrl+alt+esc"

    def validate(self) -> None:
        if self.language not in ("en", "ru"):
            raise ValueError("unsupported language")
        valid_zoom = isinstance(self.zoom_percent, int) and not isinstance(self.zoom_percent, bool)
        if not valid_zoom or self.zoom_percent not in (80, 90, 100, 110, 125, 150):
            raise ValueError("unsupported interface scale")
        if not isinstance(self.infinite, bool):
            raise ValueError("infinite must be a boolean")
        ClickSettings(
            interval_ms=self.interval_ms,
            repeats=self.repeats,
            infinite=self.infinite,
            button=MouseButton(self.button),
            click_kind=ClickKind(self.click_kind),
        ).validate()
        validate_hotkey_pair(self.start_stop_hotkey, self.emergency_stop_hotkey)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppConfig:
        config = cls(**{key: data[key] for key in cls.__dataclass_fields__ if key in data})
        config.validate()
        return config


class ConfigStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or config_dir() / "settings.json"

    def load(self) -> AppConfig:
        if not self.path.exists():
            return AppConfig()
        try:
            if self.path.stat().st_size > 64 * 1024:
                return AppConfig()
            config = AppConfig.from_dict(json.loads(self.path.read_text(encoding="utf-8")))
            return config
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return AppConfig()

    def save(self, config: AppConfig) -> None:
        config.validate()
        serialized = json.dumps(asdict(config), ensure_ascii=False, indent=2) + "\n"
        atomic_write_private_text(self.path, serialized)
