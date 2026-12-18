import pytest

from taploom.core.models import (
    ClickAction,
    ClickKind,
    ClickSettings,
    MouseButton,
    ScreenRect,
    is_point_on_screens,
)


def test_click_settings_accept_safe_defaults() -> None:
    ClickSettings().validate()


@pytest.mark.parametrize("interval", [0, 24, 60_001, True])
def test_click_settings_reject_invalid_intervals(interval: int) -> None:
    with pytest.raises(ValueError):
        ClickSettings(interval_ms=interval).validate()


@pytest.mark.parametrize("repeats", [0, -1, 1_000_001, True])
def test_click_settings_reject_invalid_repeat_counts(repeats: int) -> None:
    with pytest.raises(ValueError):
        ClickSettings(repeats=repeats).validate()


def test_click_settings_rejects_non_integer_values() -> None:
    with pytest.raises(ValueError):
        ClickSettings(interval_ms=100.5).validate()
    with pytest.raises(ValueError):
        ClickSettings(repeats=2.5).validate()


def test_click_settings_validate_infinite_mode_still_has_safe_repeat_fallback() -> None:
    ClickSettings(infinite=True, repeats=1).validate()
    with pytest.raises(ValueError):
        ClickSettings(infinite=True, repeats=0).validate()


def test_screen_membership_supports_negative_coordinates_and_multiple_displays() -> None:
    screens = (ScreenRect(-1920, 0, 1920, 1080), ScreenRect(0, 0, 2560, 1440))
    assert is_point_on_screens(-10, 20, screens)
    assert is_point_on_screens(2559, 1439, screens)
    assert not is_point_on_screens(2560, 1440, screens)
    assert not is_point_on_screens(-1921, 20, screens)


def test_click_action_round_trip() -> None:
    original = ClickAction(120, 300, MouseButton.RIGHT, ClickKind.DOUBLE, 500)
    assert ClickAction.from_dict(original.to_dict()) == original


def test_click_action_rejects_invalid_delay() -> None:
    with pytest.raises(ValueError):
        ClickAction(1, 2, delay_ms=60_001).validate()
