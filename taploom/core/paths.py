"""Conventional, private per-user storage paths."""

from __future__ import annotations

import os
import platform
import tempfile
from pathlib import Path

APP_NAME = "Taploom"


def config_dir() -> Path:
    """Return the OS-appropriate per-user configuration directory."""
    system = platform.system()
    home = Path.home()
    if system == "Windows":
        root = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    elif system == "Darwin":
        root = home / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    return root / APP_NAME


def data_dir() -> Path:
    """Return the OS-appropriate per-user application data directory."""
    system = platform.system()
    home = Path.home()
    if system == "Windows":
        root = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    elif system == "Darwin":
        root = home / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return root / APP_NAME


def log_dir() -> Path:
    """Return the application's private log directory."""
    return data_dir() / "Logs"


def scenario_dir() -> Path:
    """Return the application's saved-scenario directory."""
    return data_dir() / "Scenarios"


def ensure_private_directory(path: Path) -> None:
    """Create a user-only directory on POSIX; Windows uses inherited user ACLs."""
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != "nt":
        path.chmod(0o700)


def atomic_write_private_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text with owner-only permissions where supported."""
    ensure_private_directory(path.parent)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        if os.name != "nt":
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
