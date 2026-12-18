import json

from taploom.core.config import AppConfig, ConfigStore


def test_config_store_round_trip(tmp_path) -> None:
    path = tmp_path / "settings.json"
    store = ConfigStore(path)
    config = AppConfig(
        language="ru",
        zoom_percent=125,
        interval_ms=500,
        repeats=42,
        button="right",
        click_kind="double",
    )
    store.save(config)
    assert store.load() == config


def test_config_store_falls_back_to_defaults_for_invalid_file(tmp_path) -> None:
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"language": "xx"}), encoding="utf-8")
    assert ConfigStore(path).load() == AppConfig()


def test_config_rejects_unsupported_zoom(tmp_path) -> None:
    import pytest

    with pytest.raises(ValueError):
        AppConfig(zoom_percent=200).validate()
    with pytest.raises(ValueError):
        AppConfig(zoom_percent=True).validate()


def test_config_rejects_non_boolean_infinite_mode() -> None:
    import pytest

    with pytest.raises(ValueError):
        AppConfig(infinite=1).validate()


def test_config_store_ignores_oversized_settings_file(tmp_path) -> None:
    path = tmp_path / "settings.json"
    path.write_bytes(b" " * (64 * 1024 + 1))
    assert ConfigStore(path).load() == AppConfig()
