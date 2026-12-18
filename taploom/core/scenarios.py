"""Versioned JSON persistence for user-created click sequences."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from taploom.core.models import Scenario
from taploom.core.paths import atomic_write_private_text, ensure_private_directory, scenario_dir


class ScenarioStore:
    def __init__(self, directory: Path | None = None) -> None:
        self.directory = directory or scenario_dir()
        ensure_private_directory(self.directory)

    def _path(self, scenario_id: str) -> Path:
        try:
            uuid.UUID(scenario_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("invalid scenario identifier") from exc
        return self.directory / f"{scenario_id}.json"

    def save(self, scenario: Scenario, scenario_id: str | None = None) -> str:
        scenario.validate()
        identifier = scenario_id or str(uuid.uuid4())
        path = self._path(identifier)
        normalized = Scenario(
            name=scenario.name.strip(),
            actions=scenario.actions,
            version=scenario.version,
        )
        normalized.validate()
        duplicate = any(
            existing_id != identifier and name.casefold() == normalized.name.casefold()
            for existing_id, name in self.list()
        )
        if duplicate:
            raise ValueError("scenario names must be unique")
        payload = json.dumps(normalized.to_dict(), ensure_ascii=False, indent=2)
        atomic_write_private_text(path, payload + "\n")
        return identifier

    def load(self, scenario_id: str) -> Scenario:
        path = self._path(scenario_id)
        if path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError("scenario file exceeds the 5 MiB safety limit")
        data = json.loads(path.read_text(encoding="utf-8"))
        return Scenario.from_dict(data)

    def list(self) -> list[tuple[str, str]]:
        items: list[tuple[str, str]] = []
        for path in self.directory.glob("*.json"):
            try:
                identifier = str(uuid.UUID(path.stem))
                scenario = self.load(identifier)
                items.append((identifier, scenario.name))
            except (ValueError, OSError, json.JSONDecodeError, KeyError, TypeError):
                continue
        return sorted(items, key=lambda item: item[1].casefold())

    def rename(self, scenario_id: str, new_name: str) -> None:
        scenario = self.load(scenario_id)
        updated = Scenario(
            name=new_name.strip(),
            actions=scenario.actions,
            version=scenario.version,
        )
        self.save(updated, scenario_id=scenario_id)

    def delete(self, scenario_id: str) -> None:
        self._path(scenario_id).unlink(missing_ok=False)
