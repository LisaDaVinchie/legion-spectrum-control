"""Tests for the effects a command reports to the page's drawing."""

import json
import re

import pytest

from effects.builder import DIRECTIONS
from effects.presets import PRESET_SPECS, PRESETS, lava_wave
from effects.waves import WAVE_EFFECT
from models.legion_5_15irx10 import MODEL as LEGION_5
from utils.commands import lighting_of
from web.spectrum_web import HTML_PATH

PAGE = HTML_PATH.read_text(encoding="utf-8")


def test_multi_is_reported_per_zone(backend):
    command = "multi keyboard:color-pulse:purple,#0000ff:3 perimeter:static:off"
    assert lighting_of(backend, command) == [
        {"zone": "keyboard", "effect": "color-pulse", "colors": [[128, 0, 255], [0, 0, 255]],
         "speed": 3, "direction": 0, "clockwise": 0},
        {"zone": "perimeter", "effect": "static", "colors": [[0, 0, 0]],
         "speed": 2, "direction": 0, "clockwise": 0},
    ]


@pytest.mark.parametrize("name", list(PRESET_SPECS))
def test_presets_report_what_they_send(backend, name):
    effects = lighting_of(backend, name.upper())
    assert [(e["zone"], e["effect"]) for e in effects] == [
        (zone, effect) for zone, effect, *_ in PRESET_SPECS[name]]
    json.dumps(effects)


def test_lava_reports_the_keys_of_each_group_on_24_zones(backend):
    backend.pid = "C195"
    effects = lighting_of(backend, "lava")
    assert [(e["zone"], e["effect"], e["keys"]) for e in effects] == [
        ("keyboard", effect, codes) for effect, _speed, _colors, codes in lava_wave(LEGION_5)]
    json.dumps(effects)


def test_only_off_changes_no_effect():
    assert set(PRESETS) - set(PRESET_SPECS) == {"off"}


@pytest.mark.parametrize("command", ["", "status", "brightness 5", "logo on", "off"])
def test_other_commands_leave_the_lighting(backend, command):
    assert lighting_of(backend, command) is None


def test_the_page_can_draw_every_effect_it_offers():
    select = re.search(r'<select id="effect-select".*?</select>', PAGE, re.S)[0]
    offered = set(re.findall(r'value="([^"]+)"', select))
    used = {effect for specs in PRESET_SPECS.values() for _zone, effect, *_ in specs}
    used.add(WAVE_EFFECT)
    looks = PAGE[PAGE.index("const EFFECT_LOOKS"):PAGE.index("function showEffects")]
    assert offered | used <= set(re.findall(r"^ {12}'([a-z-]+)':", looks, re.M))


def test_the_page_uses_the_protocol_directions():
    values = re.search(r"const DIRECTION = \{([^}]+)\}", PAGE)[1]
    drawn = {name: int(value) for name, value in re.findall(r"(\w+): (\d)", values)}
    # The page draws every other value, 0 included, as moving right.
    assert drawn == {name: value for name, value in DIRECTIONS.items() if name != "right"}
