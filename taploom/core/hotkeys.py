"""Hotkey parsing independent of the operating-system listener."""

from __future__ import annotations

import re

_MODIFIERS = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "shift": "shift",
    "cmd": "cmd",
    "meta": "cmd",
}
_MODIFIER_ORDER = ("ctrl", "alt", "shift", "cmd")
_SUPPORTED_KEYS = {
    "space", "enter", "tab", "esc", "backspace", "delete", "insert", "home", "end",
    "page_up", "page_down", "up", "down", "left", "right", "caps_lock", "num_lock",
    "scroll_lock", "print_screen", "pause",
}
_KEY_ALIASES = {
    "spacebar": "space",
    "return": "enter",
    "esc": "esc",
    "escape": "esc",
    "del": "delete",
    "ins": "insert",
    "pgup": "page_up",
    "pgdn": "page_down",
}


def normalize_hotkey(value: str) -> str:
    """Normalize a key combination into pynput's angle-bracket format."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("hotkey cannot be empty")
    parts = [part.strip().lower() for part in value.split("+")]
    if any(not part for part in parts):
        raise ValueError("hotkey contains an empty key")

    modifiers: list[str] = []
    keys: list[str] = []
    for part in parts:
        # Accept both user input and our canonical pynput representation.
        if part.startswith("<") and part.endswith(">"):
            part = part[1:-1]
        if part in _MODIFIERS:
            modifier = _MODIFIERS[part]
            if modifier in modifiers:
                raise ValueError("hotkey contains a duplicate modifier")
            modifiers.append(modifier)
            continue
        part = _KEY_ALIASES.get(part, part)
        is_function_key = re.fullmatch(r"f(?:[1-9]|1[0-9]|2[0-4])", part) is not None
        is_character = re.fullmatch(r"[a-z0-9]", part) is not None
        if not (is_function_key or is_character or part in _SUPPORTED_KEYS):
            raise ValueError(f"unsupported hotkey key: {part}")
        keys.append(part)

    if len(keys) != 1:
        raise ValueError("hotkey must contain exactly one non-modifier key")
    if len(set(modifiers)) != len(modifiers):
        raise ValueError("hotkey contains duplicate modifiers")
    ordered_modifiers = [item for item in _MODIFIER_ORDER if item in modifiers]
    return "+".join([*(f"<{item}>" for item in ordered_modifiers), f"<{keys[0]}>"])


def validate_hotkey_pair(start_stop: str, emergency_stop: str) -> tuple[str, str]:
    start = normalize_hotkey(start_stop)
    emergency = normalize_hotkey(emergency_stop)
    if start == emergency:
        raise ValueError("start/stop and emergency-stop hotkeys must be different")
    return start, emergency
