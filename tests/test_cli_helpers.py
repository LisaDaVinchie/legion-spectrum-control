"""Tests for key-name resolution and keymap rendering used by the CLI."""

import pytest

from models.legion_pro7_16iax10h import MODEL, ZONES
from utils.cli_helpers import format_keymap, resolve_key


def test_resolve_key_by_name():
    assert resolve_key("ESC", MODEL) == [MODEL.by_name["esc"].code]


def test_resolve_key_by_group():
    expected = [MODEL.by_name[n].code for n in ("w", "a", "s", "d")]
    assert resolve_key("wasd", MODEL) == expected


def test_resolve_key_by_hex():
    assert resolve_key("0x0042", MODEL) == [0x0042]


def test_resolve_key_unknown_raises():
    with pytest.raises(ValueError):
        resolve_key("nope", MODEL)


def test_format_keymap_lists_names_groups_and_zones():
    text = format_keymap(MODEL, ZONES)
    esc = MODEL.by_name["esc"]
    assert f"esc{' ' * 12} 0x{esc.code:04x}" in text
    assert "wasd" in text and "w, a, s, d" in text
    assert f"keyboard{' ' * 7} {len(ZONES['keyboard'])} keys" in text


def test_keymap_command_runs_without_device(monkeypatch, capsys):
    from cli import spectrum_ctl  # pylint: disable=import-outside-toplevel

    def fail():
        raise AssertionError("keymap must not open the device")

    monkeypatch.setattr(spectrum_ctl, "open_device", fail)
    monkeypatch.setattr("sys.argv", ["spectrum-ctl", "keymap"])
    spectrum_ctl.main()
    assert "KEY GROUPS:" in capsys.readouterr().out
