"""Tests for effect encoding and color parsing."""

import struct

import pytest

from effects import commands
from effects.builder import DIRECTIONS, build_effect
from effects.commands import (
    EFFECTS, EFFECTS_WITH_DIRECTION, cmd_multi, parse_color, parse_preset_args, parse_zone_spec,
)
from models.legion_5_15irx10 import MODEL as LEGION_5
from models.legion_pro7_16iax10h import MODEL as PRO7


@pytest.mark.parametrize("text, expected", [
    ("red", (255, 0, 0)),
    ("  White ", (255, 255, 255)),
    ("#FF8800", (255, 136, 0)),
    ("ff8800", (255, 136, 0)),
    ("1,2,3", (1, 2, 3)),
])
def test_parse_color_accepts_supported_formats(text, expected):
    assert parse_color(text) == expected


def test_parse_color_rejects_garbage():
    with pytest.raises(ValueError):
        parse_color("not-a-color")


def test_build_effect_encodes_colors_and_keycodes():
    blob = build_effect(1, 11, [(1, 2, 3)], [0x0001, 0x0102], speed=2)
    header = bytes([1, 0x06, 0x01, 11, 0x02, 2, 0x03, 0, 0x04, 0, 0x05, 0x02, 0x06, 0x00])
    expected = header + bytes([1, 1, 2, 3, 2]) + struct.pack('<HH', 0x0001, 0x0102)
    assert blob == expected


def test_build_effect_without_colors_uses_matching_color_mode():
    # color_mode byte sits at index 11: 0x01 for animated, 0x00 for static.
    assert build_effect(1, 2, [], [0x0065])[11] == 0x01
    assert build_effect(1, 11, [], [0x0065])[11] == 0x00


def _direction_byte(effect, **options):
    return build_effect(1, EFFECTS[effect], [], [0x0001], **options)[9]


@pytest.mark.parametrize("effect", sorted(EFFECTS))
def test_only_waves_get_a_default_direction(effect):
    # Lava Keys lit one zone at a time on the 24-zone keyboard without it.
    expected = DIRECTIONS["right"] if effect in EFFECTS_WITH_DIRECTION else 0
    assert _direction_byte(effect) == expected


def test_a_given_direction_is_kept():
    # Confirmed on a C195: 4 moves left to right.
    assert DIRECTIONS == {"up": 1, "down": 2, "left": 3, "right": 4}
    assert _direction_byte("color-wave", direction=DIRECTIONS["left"]) == 3


@pytest.fixture(name="sent")
def fixture_sent(monkeypatch):
    """Records the effects cmd_multi sends."""
    sent = []
    monkeypatch.setattr(commands, "get_profile", lambda dev: 1)
    monkeypatch.setattr(commands, "send_effects",
                        lambda dev, profile, effects: sent.append(effects))
    return sent


@pytest.mark.parametrize("effect", ["rain", "ripple", "type"])
def test_multi_rejects_effects_the_model_cannot_run(sent, effect):
    specs = [("keyboard", effect, [], 2, 0, 0)]
    with pytest.raises(ValueError, match=f"Legion 5 .* cannot run '{effect}'"):
        cmd_multi(None, LEGION_5, specs)
    assert not sent
    cmd_multi(None, PRO7, specs)
    assert len(sent) == 1


def test_multi_rejects_more_colors_than_the_model_takes(sent):
    def specs(count):
        return [("keyboard", "color-wave", [(255, 0, 0)] * count, 2, 0, 0)]

    with pytest.raises(ValueError, match="'color-wave' takes at most 4 colors .* got 5"):
        cmd_multi(None, LEGION_5, specs(5))
    assert not sent
    cmd_multi(None, LEGION_5, specs(4))
    cmd_multi(None, PRO7, specs(5))
    assert len(sent) == 2


def test_parse_zone_spec_defaults_and_full_form():
    assert parse_zone_spec("Keyboard:Static") == ("keyboard", "static", [], 2, 0, 0)
    assert parse_zone_spec("logo:color-pulse:red,#0000ff:3") == (
        "logo", "color-pulse", [(255, 0, 0), (0, 0, 255)], 3, 0, 0)


@pytest.mark.parametrize("spec, message", [
    ("keyboard", "Invalid spec"),
    ("keyboard:sparkle", "Unknown effect"),
    ("keyboard:static:notacolor", "Invalid color"),
])
def test_parse_zone_spec_rejects_bad_specs(spec, message):
    with pytest.raises(ValueError, match=message):
        parse_zone_spec(spec)


ZONES = ("keyboard", "perimeter", "logo", "all")


def test_parse_preset_args_reads_zones_colors_and_options():
    assert parse_preset_args(["rainbow-wave", "keyboard", "perimeter", "--speed", "1",
                              "--dir", "UP", "--ccw"], ZONES) == (
        "rainbow-wave", ["keyboard", "perimeter"], [], 1, 1, 2)
    assert parse_preset_args(["static", "#ff8800"], ZONES) == (
        "static", ["all"], [(255, 136, 0)], 2, 0, 0)


@pytest.mark.parametrize("args, message", [
    ([], "Usage: preset"),
    (["sparkle"], "Unknown effect"),
    (["static", "--speed"], "--speed needs a value"),
    (["static", "--dir", "sideways"], "Unknown direction"),
    (["static", "plaid"], "Unknown argument: plaid"),
])
def test_parse_preset_args_rejects_bad_input(args, message):
    with pytest.raises(ValueError, match=message):
        parse_preset_args(args, ZONES)


def test_parse_preset_args_reads_color_lists_and_rgb_triples():
    assert parse_preset_args(["color-pulse", "keyboard", "red,blue"], ZONES)[2] == [
        (255, 0, 0), (0, 0, 255)]
    assert parse_preset_args(["static", "255,0,0"], ZONES)[2] == [(255, 0, 0)]
