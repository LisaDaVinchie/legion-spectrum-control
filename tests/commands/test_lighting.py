"""Tests for the effects a command reports to the page's drawing."""

import json
import re

import pytest

from effects.builder import DIRECTIONS
from effects.presets import PRESET_SPECS, PRESETS
from utils.commands import lighting_of
from web.spectrum_web import HTML_PATH

PAGE = HTML_PATH.read_text(encoding="utf-8")


def test_multi_is_reported_per_zone():
    assert lighting_of("multi keyboard:color-pulse:purple,#0000ff:3 perimeter:static:off") == [
        {"zone": "keyboard", "effect": "color-pulse", "colors": [[128, 0, 255], [0, 0, 255]],
         "speed": 3, "direction": 0, "clockwise": 0},
        {"zone": "perimeter", "effect": "static", "colors": [[0, 0, 0]],
         "speed": 2, "direction": 0, "clockwise": 0},
    ]


@pytest.mark.parametrize("name", list(PRESET_SPECS))
def test_presets_report_what_they_send(name):
    effects = lighting_of(name.upper())
    assert [(e["zone"], e["effect"]) for e in effects] == [
        (zone, effect) for zone, effect, *_ in PRESET_SPECS[name]]
    json.dumps(effects)


def test_only_off_changes_no_effect():
    assert set(PRESETS) - set(PRESET_SPECS) == {"off"}


@pytest.mark.parametrize("command", ["", "status", "brightness 5", "logo on", "off"])
def test_other_commands_leave_the_lighting(command):
    assert lighting_of(command) is None


def test_the_page_can_draw_every_effect_it_offers():
    select = re.search(r'<select id="effect-select".*?</select>', PAGE, re.S)[0]
    offered = set(re.findall(r'value="([^"]+)"', select))
    used = {effect for specs in PRESET_SPECS.values() for _zone, effect, *_ in specs}
    looks = PAGE[PAGE.index("const EFFECT_LOOKS"):PAGE.index("function showEffects")]
    assert offered | used <= set(re.findall(r"^ {12}'([a-z-]+)':", looks, re.M))


def test_the_page_uses_the_protocol_directions():
    values = re.search(r"const DIRECTION = \{([^}]+)\}", PAGE)[1]
    drawn = {name: int(value) for name, value in re.findall(r"(\w+): (\d)", values)}
    # The page draws every other value, 0 included, as moving right.
    assert drawn == {name: value for name, value in DIRECTIONS.items() if name != "right"}
