"""Tests for spectrum-ctl's routing: backend commands, direct commands, keymap."""

import pytest

from cli import spectrum_ctl
from utils.backend import DeviceNotFoundError
from utils.hid_helpers import SpectrumDevice


@pytest.fixture(name="chosen")
def fixture_chosen(monkeypatch, backend):
    """Route backend creation to the FakeBackend; record the kind asked for."""
    kinds = []
    closed = []
    monkeypatch.setattr(spectrum_ctl, "create_backend", lambda kind: kinds.append(kind) or backend)
    monkeypatch.setattr(backend, "close", lambda: closed.append(True))
    monkeypatch.setattr(spectrum_ctl.os, "geteuid", lambda: 1000)
    return kinds, closed


def test_no_arguments_prints_the_usage(capsys):
    assert spectrum_ctl.main([]) == 0
    assert "BACKEND (optional" in capsys.readouterr().out


def test_lighting_commands_run_on_the_backend_without_root(chosen, backend, capsys):
    kinds, closed = chosen
    assert spectrum_ctl.main(["brightness", "4"]) == 0
    assert capsys.readouterr().out == "Brightness: 4\n"
    assert kinds == ["dbus"] and closed == [True]
    assert backend.calls == [("set_brightness", 4)]


def test_backend_option_is_honoured(chosen):
    kinds, _ = chosen
    assert spectrum_ctl.main(["--backend", "local", "white"]) == 0
    assert kinds == ["local"]


@pytest.mark.parametrize("argv", [["--backend"], ["--backend", "usb", "white"]])
def test_bad_backend_option_fails(argv, capsys):
    assert spectrum_ctl.main(argv) == 1
    assert "--backend takes one of" in capsys.readouterr().out


def test_backend_errors_exit_1_with_the_reason(chosen, backend, capsys):
    backend.raise_error = DeviceNotFoundError()
    assert spectrum_ctl.main(["logo", "on"]) == 1
    assert capsys.readouterr().out.startswith("ERROR: Spectrum device not found")
    assert chosen[1] == [True]  # closed even on failure


def test_unknown_command_points_to_the_help(chosen, capsys):  # pylint: disable=unused-argument
    assert spectrum_ctl.main(["dance"]) == 1
    assert "Run with no arguments for help." in capsys.readouterr().out


@pytest.mark.parametrize("cmd", spectrum_ctl.DIRECT_COMMANDS)
def test_direct_commands_need_root(monkeypatch, capsys, cmd):
    monkeypatch.setattr(spectrum_ctl.os, "geteuid", lambda: 1000)
    assert spectrum_ctl.main([cmd, "1"]) == 1
    assert "needs root" in capsys.readouterr().out


def test_profile_as_root_drives_the_device(monkeypatch, tmp_path, capsys):
    node = tmp_path / "hidraw0"
    node.touch()
    profiles = []
    monkeypatch.setattr(spectrum_ctl.os, "geteuid", lambda: 0)
    monkeypatch.setattr(spectrum_ctl, "detect_spectrum_device",
                        lambda: SpectrumDevice(str(node), "C197"))
    monkeypatch.setattr(spectrum_ctl, "set_profile", lambda dev, n: profiles.append(n))
    assert spectrum_ctl.main(["profile", "2"]) == 0
    assert profiles == [2] and capsys.readouterr().out == "Profile: 2\n"
    assert spectrum_ctl.main(["profile"]) == 1


def test_direct_command_without_a_device(monkeypatch, capsys):
    monkeypatch.setattr(spectrum_ctl.os, "geteuid", lambda: 0)
    monkeypatch.setattr(spectrum_ctl, "detect_spectrum_device", lambda: None)
    assert spectrum_ctl.main(["info"]) == 1
    assert "Spectrum device not found" in capsys.readouterr().out
