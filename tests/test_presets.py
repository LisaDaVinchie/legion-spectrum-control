"""Tests for the quick presets on models with and without some zones."""

import pytest

from effects import presets
from models.base import ZONE_KEYBOARD, ZONE_PERIMETER, Key, KeyboardModel
from models.legion_pro7_16iax10h import MODEL as PRO7

KEYBOARD_ONLY = KeyboardModel(
    pid="X", display_name="keyboard only",
    keys=[Key("z1", 0x0001, ZONE_KEYBOARD, col=1, col_span=1, row=1, row_span=1)],
)


@pytest.fixture(name="calls")
def fixture_calls(monkeypatch):
    """Record the device calls a preset makes."""
    calls = {"zones": None, "logo": []}
    monkeypatch.setattr(presets, "cmd_multi",
                        lambda dev, model, specs: calls.update(zones=[s[0] for s in specs]))
    monkeypatch.setattr(presets, "set_logo_status", lambda dev, on: calls["logo"].append(on))
    monkeypatch.setattr(presets, "get_brightness", lambda dev: 5)
    monkeypatch.setattr(presets, "set_brightness", lambda dev, level: None)
    return calls


@pytest.mark.parametrize("preset", [presets.white, presets.rgb, presets.stealth,
                                    presets.lights_on])
def test_presets_skip_zones_the_model_lacks(calls, preset):
    preset(None, KEYBOARD_ONLY)
    assert calls["zones"] == [ZONE_KEYBOARD]
    assert not calls["logo"]


def test_presets_use_every_zone_on_the_pro7(calls):
    presets.rgb(None, PRO7)
    assert calls["zones"] == [ZONE_KEYBOARD, ZONE_PERIMETER, "logo"]
    assert calls["logo"] == [True]


@pytest.mark.parametrize("name, message", [
    ("white", "White keyboard, other zones off"),
    ("rgb", "Rainbow wave on all zones"),
    ("stealth", "All lights off"),
    ("on", "All lights on: full white, max brightness"),
    ("off", "All lights off"),
])
def test_presets_return_what_they_did(calls, name, message):  # pylint: disable=unused-argument
    assert presets.PRESETS[name](None, PRO7) == message
