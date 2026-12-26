"""Tests for effect encoding and color parsing."""

import struct

import pytest

from effects.builder import build_effect
from effects.commands import parse_color, parse_preset_args, parse_zone_spec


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
