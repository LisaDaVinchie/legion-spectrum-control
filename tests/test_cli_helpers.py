"""Tests for key-name resolution and keymap rendering used by the CLI."""

import pytest

from models.legion_pro7_16iax10h import MODEL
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
    text = format_keymap(MODEL)
    assert "MODEL: Legion Pro 7 16IAX10H (PID C197)" in text
    esc = MODEL.by_name["esc"]
    assert f"esc{' ' * 12} 0x{esc.code:04x}" in text
    assert "wasd" in text and "w, a, s, d" in text
    assert f"keyboard{' ' * 7} {len(MODEL.zone_codes['keyboard'])} keys" in text


def test_keymap_command_runs_without_device(monkeypatch, capsys):
    from cli import spectrum_ctl  # pylint: disable=import-outside-toplevel

    def fail():
        raise AssertionError("keymap must not open the device")

    monkeypatch.setattr(spectrum_ctl, "open_device", fail)
    monkeypatch.setattr(spectrum_ctl, "detect_spectrum_device", lambda: None)
    monkeypatch.setenv("LEGION_MODEL_PID", "C197")
    monkeypatch.setattr("sys.argv", ["spectrum-ctl", "keymap"])
    spectrum_ctl.main()
    assert "KEY GROUPS:" in capsys.readouterr().out


def test_cli_exits_when_no_device_and_no_override(monkeypatch, capsys):
    from cli import spectrum_ctl  # pylint: disable=import-outside-toplevel

    monkeypatch.setattr(spectrum_ctl, "detect_spectrum_device", lambda: None)
    monkeypatch.delenv("LEGION_MODEL_PID", raising=False)
    monkeypatch.setattr("sys.argv", ["spectrum-ctl", "keymap"])
    with pytest.raises(SystemExit):
        spectrum_ctl.main()
    assert "LEGION_MODEL_PID" in capsys.readouterr().out
