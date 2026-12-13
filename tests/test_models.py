"""Tests for the keyboard model registry and data validation."""

import pytest

from models.base import ALL_KEY, ZONE_KEYBOARD, ZONE_PERIMETER, Key, KeyboardModel
from models.registry import (
    ENV_OVERRIDE_VAR, UnknownModelError, get_model, get_model_for_detected_pid,
)


def test_get_model_is_case_insensitive():
    assert get_model("c197").pid == "C197"


def test_get_model_unknown_pid_raises():
    with pytest.raises(UnknownModelError):
        get_model("FFFF")


def test_env_override_takes_precedence(monkeypatch):
    monkeypatch.setenv(ENV_OVERRIDE_VAR, "FFFF")
    with pytest.raises(UnknownModelError):
        get_model_for_detected_pid("C197")


def test_keyboard_key_requires_grid_position():
    with pytest.raises(ValueError):
        Key("esc", 0x0001, ZONE_KEYBOARD)


def test_non_keyboard_key_rejects_grid_position():
    with pytest.raises(ValueError):
        Key("p1", 0x01f5, ZONE_PERIMETER, col=1, col_span=1, row=1, row_span=1)


def test_model_rejects_duplicate_codes():
    keys = [Key("a", 0x0001, ZONE_PERIMETER), Key("b", 0x0001, ZONE_PERIMETER)]
    with pytest.raises(ValueError):
        KeyboardModel(pid="X", display_name="X", keys=keys)


def test_model_rejects_group_with_unknown_key():
    keys = [Key("a", 0x0001, ZONE_PERIMETER)]
    with pytest.raises(ValueError):
        KeyboardModel(pid="X", display_name="X", keys=keys, groups={"g": ["zz"]})


def test_get_model_without_device_or_override_raises(monkeypatch):
    monkeypatch.delenv(ENV_OVERRIDE_VAR, raising=False)
    with pytest.raises(UnknownModelError, match=ENV_OVERRIDE_VAR):
        get_model_for_detected_pid(None)


def test_zone_codes_lists_only_zones_the_model_has():
    keys = [Key("a", 0x0001, ZONE_PERIMETER), Key("b", 0x0002, ZONE_PERIMETER)]
    model = KeyboardModel(pid="X", display_name="X", keys=keys)
    assert model.zone_codes == {ZONE_PERIMETER: [0x0001, 0x0002], "all": [ALL_KEY]}
