"""Tests for LocalBackend, the in-process SpectrumBackend."""

import subprocess
import sys
from types import SimpleNamespace

import pytest

from utils.backend import LocalBackend, SpectrumBackend
from utils.backend import local


def test_local_backend_is_a_spectrum_backend():
    assert isinstance(LocalBackend(), SpectrumBackend)


def test_spectrum_backend_cannot_be_instantiated():
    with pytest.raises(TypeError):
        SpectrumBackend()  # pylint: disable=abstract-class-instantiated


@pytest.mark.parametrize("method, target, args", [
    ("sensors", "read_sensors", ()),
    ("set_led", "write_led", ("ylogo", 1)),
])
def test_sysfs_methods_delegate(monkeypatch, method, target, args):
    calls = []
    monkeypatch.setattr(local, target, lambda *a: calls.append(a) or "result")
    assert getattr(LocalBackend(), method)(*args) == "result"
    assert calls == [args]


@pytest.mark.parametrize("method", ["send_static_keys", "send_effect_groups"])
def test_hid_methods_delegate(monkeypatch, method):
    calls = []
    monkeypatch.setattr(local.hid_preview, method, lambda arg: calls.append(arg) or True)
    assert getattr(LocalBackend(), method)("payload") is True
    assert calls == ["payload"]


def test_model_describes_the_detected_model(monkeypatch):
    monkeypatch.setattr(local, "detected_model", lambda: "the-model")
    monkeypatch.setattr(local, "model_payload", lambda model: {"of": model})
    assert LocalBackend().model() == {"of": "the-model"}


def test_run_command_runs_the_cli_and_drops_the_device_banner(monkeypatch):
    seen = {}

    def fake_run(argv, **kwargs):
        seen.update(argv=argv, **kwargs)
        return SimpleNamespace(returncode=0,
                               stdout="Using device: /dev/hidraw3\nBrightness: 5\n",
                               stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert LocalBackend().run_command(["brightness", "5"]) == (True, "Brightness: 5")
    assert seen["argv"] == [sys.executable, "-m", "cli.spectrum_ctl", "brightness", "5"]
    assert seen["cwd"] == local.SRC_DIR
    assert (local.SRC_DIR / "cli" / "spectrum_ctl.py").is_file()


def test_run_command_reports_a_failing_exit_code(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda argv, **kwargs: SimpleNamespace(
        returncode=1, stdout="", stderr="Unknown command"))
    assert LocalBackend().run_command(["bogus"]) == (False, "Unknown command")
