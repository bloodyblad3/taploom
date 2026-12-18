import pytest

from taploom.core.hotkeys import normalize_hotkey, validate_hotkey_pair


def test_normalizes_common_hotkey_syntax() -> None:
    assert normalize_hotkey("CTRL + Alt + Space") == "<ctrl>+<alt>+<space>"
    assert normalize_hotkey("control+shift+F12") == "<ctrl>+<shift>+<f12>"
    assert normalize_hotkey("alt+ctrl+x") == "<ctrl>+<alt>+<x>"
    assert normalize_hotkey("alt+escape") == "<alt>+<esc>"


@pytest.mark.parametrize(
    "value",
    [
        "",
        "ctrl++a",
        "ctrl+alt",
        "ctrl+a+b",
        "ctrl+ctrl+x",
        "ctrl+bad key",
        "ctrl+alt+nonexistent",
    ],
)
def test_rejects_ambiguous_hotkeys(value: str) -> None:
    with pytest.raises(ValueError):
        normalize_hotkey(value)


def test_start_stop_and_emergency_hotkeys_must_differ() -> None:
    assert validate_hotkey_pair("ctrl+alt+space", "ctrl+alt+esc") == (
        "<ctrl>+<alt>+<space>",
        "<ctrl>+<alt>+<esc>",
    )
    with pytest.raises(ValueError):
        validate_hotkey_pair("ctrl+alt+x", "control+alt+x")


def test_canonical_pynput_hotkeys_can_be_validated_twice() -> None:
    first_pass = validate_hotkey_pair("ctrl+alt+space", "ctrl+alt+esc")
    assert validate_hotkey_pair(*first_pass) == first_pass
    assert normalize_hotkey(first_pass[0]) == first_pass[0]
