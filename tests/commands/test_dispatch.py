"""Tests for the spectrum-ctl command language, mapped onto typed backend calls."""

import pytest

from effects.presets import PRESETS
from utils.backend import DeviceNotFoundError
from utils.commands.dispatch import run_command, run_words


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


def test_preset_resolves_zones_with_the_backends_model(backend):
    output = run_command(backend, "preset color-wave keyboard,logo red,blue --speed 3 --dir left")
    assert output == "color-wave on keyboard,logo"
    assert backend.calls == [("apply_zone_effects", [
        ("keyboard,logo", "color-wave", [(255, 0, 0), (0, 0, 255)], 3, 4, 0)])]


def test_static_preset_defaults_to_white_on_all_zones(backend):
    assert run_command(backend, "preset static") == "static on all"
    assert backend.calls == [
        ("apply_zone_effects", [("all", "static", [(255, 255, 255)], 2, 0, 0)])]


def test_keys_resolve_names_groups_and_codes(backend):
    assert run_command(backend, "keys esc:red 0x0002:blue") == "Set 2 individual keys"
    (call,) = backend.calls
    assert call[0] == "send_static_keys"
    assert set(call[1].values()) == {(255, 0, 0), (0, 0, 255)} and call[1][2] == (0, 0, 255)


def test_keys_without_a_device_raise(backend, monkeypatch):
    monkeypatch.setattr(backend, "send_static_keys", lambda key_colors: False)
    with pytest.raises(DeviceNotFoundError):
        run_command(backend, "keys esc:red")


@pytest.mark.parametrize("command, message", [
    ("preset", "Usage: preset"),
    ("preset sparkle", "Unknown effect"),
    ("keys", "Usage: keys"),
    ("keys esc", "Invalid: esc"),
    ("keys nosuchkey:red", "Unknown key"),
])
def test_bad_preset_and_keys_raise_before_any_write(backend, command, message):
    with pytest.raises(ValueError, match=message):
        run_command(backend, command)
    assert not backend.calls


def test_run_words_keeps_quoted_arguments_whole(backend):
    assert run_words(backend, ["keys", "esc:255, 0, 0"]) == "Set 1 individual keys"
