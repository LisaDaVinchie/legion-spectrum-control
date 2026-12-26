"""Tests for the page's /api commands, mapped onto typed backend calls."""

import pytest

from effects.presets import PRESETS
from web.commands import run_command


def test_status_keeps_the_lines_the_page_parses(backend):
    assert run_command(backend, "status").split("\n") == [
        "Brightness: 5/9", "Profile:    2", "Logo:       on"]


def test_status_without_a_logo_has_no_logo_line(backend):
    backend.status = {"brightness": 0, "profile": 1, "logo": None}
    assert "Logo" not in run_command(backend, "status")


def test_brightness(backend):
    assert run_command(backend, "brightness 7") == "Brightness: 7"
    assert backend.calls == [("set_brightness", 7)]


@pytest.mark.parametrize("word, on", [("on", True), ("YES", True), ("off", False)])
def test_logo(backend, word, on):
    assert run_command(backend, f"logo {word}") == f"Logo: {'on' if on else 'off'}"
    assert backend.calls == [("set_logo", on)]


def test_multi_parses_each_zone_spec(backend):
    output = run_command(backend, "multi keyboard:rain:cyan:3 perimeter:rainbow-wave")
    assert output == "Applied effects to: keyboard, perimeter"
    assert backend.calls == [("apply_zone_effects", [
        ("keyboard", "rain", [(0, 255, 255)], 3, 0, 0),
        ("perimeter", "rainbow-wave", [], 2, 0, 0),
    ])]


@pytest.mark.parametrize("name", list(PRESETS))
def test_presets_go_to_apply_preset(backend, name):
    assert run_command(backend, name.upper()) == f"{name} applied"
    assert backend.calls == [("apply_preset", name)]


@pytest.mark.parametrize("command, message", [
    ("", "Empty command"),
    ("profile 2", "Unknown command: profile"),
    ("brightness", "Usage: brightness"),
    ("brightness high", "invalid literal"),
    ("logo", "Usage: logo"),
    ("multi", "Usage: multi"),
    ("multi keyboard", "Invalid spec"),
    ("multi keyboard:sparkle", "Unknown effect: sparkle"),
])
def test_bad_commands_raise_value_error_before_any_write(backend, command, message):
    with pytest.raises(ValueError, match=message):
        run_command(backend, command)
    assert not backend.calls
