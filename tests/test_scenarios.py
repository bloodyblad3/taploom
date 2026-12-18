import json

import pytest

from taploom.core.models import ClickAction, ClickKind, MouseButton, Scenario
from taploom.core.scenarios import ScenarioStore


def make_scenario(name: str = "Form flow") -> Scenario:
    return Scenario(
        name,
        (
            ClickAction(10, 20, MouseButton.LEFT, ClickKind.SINGLE, 0),
            ClickAction(30, 40, MouseButton.RIGHT, ClickKind.DOUBLE, 125),
        ),
    )


def test_scenario_serialization_round_trip() -> None:
    original = make_scenario()
    restored = Scenario.from_dict(original.to_dict())
    assert restored == original


def test_scenario_validation_rejects_empty_name_or_actions() -> None:
    with pytest.raises(ValueError):
        Scenario("  ", (ClickAction(1, 1),)).validate()
    with pytest.raises(ValueError):
        Scenario("Empty", ()).validate()


def test_store_saves_loads_renames_lists_and_deletes(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    identifier = store.save(make_scenario())
    assert store.load(identifier) == make_scenario()
    assert store.list() == [(identifier, "Form flow")]

    store.rename(identifier, "Updated flow")
    assert store.load(identifier).name == "Updated flow"
    assert store.list() == [(identifier, "Updated flow")]

    store.delete(identifier)
    assert store.list() == []
    with pytest.raises(FileNotFoundError):
        store.load(identifier)


def test_store_uses_atomic_temp_write_and_rejects_invalid_ids(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    with pytest.raises(ValueError):
        store.load("../settings")
    identifier = store.save(make_scenario())
    assert (tmp_path / f"{identifier}.json").exists()
    assert not (tmp_path / f"{identifier}.json.tmp").exists()


def test_store_skips_corrupt_scenarios_in_listing(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    good_id = store.save(make_scenario())
    bad_id = "a1b2c3d4-e5f6-4789-8123-123456789abc"
    (tmp_path / f"{bad_id}.json").write_text("{broken", encoding="utf-8")
    assert store.list() == [(good_id, "Form flow")]


def test_store_rejects_unknown_schema_version(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    identifier = store.save(make_scenario())
    path = tmp_path / f"{identifier}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["version"] = 99
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError):
        store.load(identifier)


def test_store_rejects_oversized_scenario_file(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    identifier = store.save(make_scenario())
    path = tmp_path / f"{identifier}.json"
    path.write_bytes(b" " * (5 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="5 MiB"):
        store.load(identifier)


def test_store_rejects_duplicate_names_case_insensitively(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    first_id = store.save(make_scenario("Daily flow"))
    with pytest.raises(ValueError, match="unique"):
        store.save(make_scenario("daily FLOW"))
    assert store.load(first_id).name == "Daily flow"


def test_rename_to_duplicate_name_keeps_original_scenario(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    first_id = store.save(make_scenario("First"))
    second_id = store.save(make_scenario("Second"))
    with pytest.raises(ValueError, match="unique"):
        store.rename(second_id, "First")
    assert store.load(second_id).name == "Second"
    assert store.load(first_id).name == "First"


def test_store_rejects_action_entries_that_are_not_objects(tmp_path) -> None:
    store = ScenarioStore(tmp_path)
    identifier = store.save(make_scenario())
    path = tmp_path / f"{identifier}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["actions"][0] = None
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="action must be an object"):
        store.load(identifier)

    assert store.list() == []
