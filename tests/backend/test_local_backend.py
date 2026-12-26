"""Tests for LocalBackend, the in-process SpectrumBackend."""

import pytest

from utils.backend import MAX_BRIGHTNESS, DeviceNotFoundError, LocalBackend, SpectrumBackend
from utils.backend import local
from utils.hid_helpers import SpectrumDevice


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


@pytest.fixture(name="device")
def fixture_device(monkeypatch, tmp_path):
    """A fake Pro 7 (logo) or Legion 5 (no logo) controller; records writes."""
    state = {"pid": "C197", "brightness": 5, "writes": [], "found": True}
    node = tmp_path / "hidraw0"
    node.touch()

    def detect():
        return SpectrumDevice(str(node), state["pid"]) if state["found"] else None

    def record(name):
        return lambda dev, *args: state["writes"].append((name, *args))

    monkeypatch.setattr(local, "detect_spectrum_device", detect)
    monkeypatch.setattr(local.ops, "get_brightness", lambda dev: state["brightness"])
    monkeypatch.setattr(local.ops, "get_profile", lambda dev: 2)
    monkeypatch.setattr(local.ops, "get_logo_status", lambda dev: True)
    monkeypatch.setattr(local.ops, "set_brightness", record("set_brightness"))
    monkeypatch.setattr(local.ops, "set_logo_status", record("set_logo_status"))
    monkeypatch.setattr(local, "cmd_multi", record("cmd_multi"))
    return state


@pytest.mark.parametrize("call", [
    lambda b: b.device_status(), lambda b: b.apply_preset("white"),
    lambda b: b.apply_zone_effects([]), lambda b: b.set_brightness(1),
    lambda b: b.set_logo(True),
])
def test_device_methods_without_a_device_raise(device, call):
    device["found"] = False
    with pytest.raises(DeviceNotFoundError):
        call(LocalBackend())


def test_device_status_reports_the_logo_only_when_present(device):
    assert LocalBackend().device_status() == {"brightness": 5, "profile": 2, "logo": True}
    device["pid"] = "C195"
    assert LocalBackend().device_status()["logo"] is None


def test_apply_preset_runs_the_named_preset(monkeypatch, device):  # pylint: disable=unused-argument
    seen = []
    monkeypatch.setitem(local.PRESETS, "white",
                        lambda dev, model: seen.append(model.pid) or "done")
    assert LocalBackend().apply_preset("white") == "done"
    assert seen == ["C197"]


def test_apply_preset_rejects_unknown_names(device):
    with pytest.raises(ValueError, match="Unknown preset"):
        LocalBackend().apply_preset("disco")
    assert not device["writes"]


def test_apply_zone_effects_raises_brightness_only_from_zero(device):
    specs = [("keyboard", "static", [(1, 2, 3)], 2, 0, 0)]
    LocalBackend().apply_zone_effects(specs)
    assert [w[0] for w in device["writes"]] == ["cmd_multi"]
    device["brightness"] = 0
    LocalBackend().apply_zone_effects(specs)
    assert device["writes"][-1] == ("set_brightness", local.DEFAULT_BRIGHTNESS)


@pytest.mark.parametrize("level", [-1, MAX_BRIGHTNESS + 1])
def test_set_brightness_rejects_out_of_range(device, level):
    with pytest.raises(ValueError):
        LocalBackend().set_brightness(level)
    assert not device["writes"]


def test_set_brightness_writes_the_level(device):
    LocalBackend().set_brightness(MAX_BRIGHTNESS)
    assert device["writes"] == [("set_brightness", MAX_BRIGHTNESS)]


def test_set_logo_needs_a_logo(device):
    LocalBackend().set_logo(False)
    assert device["writes"] == [("set_logo_status", False)]
    device["pid"] = "C195"
    with pytest.raises(ValueError, match="no lid logo"):
        LocalBackend().set_logo(True)


def test_close_is_a_harmless_default():
    backend = LocalBackend()
    backend.close()
    backend.close()
