from pathlib import Path

from taploom.core import paths


def test_windows_paths_use_roaming_and_local_appdata(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(paths.platform, "system", lambda: "Windows")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))

    assert paths.config_dir() == tmp_path / "Roaming" / "Taploom"
    assert paths.data_dir() == tmp_path / "Local" / "Taploom"


def test_macos_paths_use_application_support(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(paths.platform, "system", lambda: "Darwin")
    assert paths.config_dir() == Path.home() / "Library" / "Application Support" / "Taploom"
    assert paths.data_dir() == Path.home() / "Library" / "Application Support" / "Taploom"


def test_linux_paths_respect_xdg_environment(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(paths.platform, "system", lambda: "Linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    assert paths.config_dir() == tmp_path / "config" / "Taploom"
    assert paths.data_dir() == tmp_path / "data" / "Taploom"


def test_private_directory_and_atomic_file_permissions(tmp_path) -> None:
    import os
    import stat

    if os.name == "nt":
        import pytest

        pytest.skip("POSIX mode bits are not used for Windows ACLs")

    directory = tmp_path / "private"
    paths.ensure_private_directory(directory)
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700

    destination = directory / "settings.json"
    paths.atomic_write_private_text(destination, '{"safe": true}\n')
    assert destination.read_text(encoding="utf-8") == '{"safe": true}\n'
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600
    assert list(directory.glob("*.tmp")) == []
