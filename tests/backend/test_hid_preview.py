"""Tests for the web UI's direct HID preview writes."""

import struct

import pytest

from utils.backend import hid_preview


def _legacy_effect(effect_no, effect_type, speed, colors, codes):
    """Byte layout the web server built inline before it reused effects.builder."""
    blob = bytes([effect_no, 0x06, 0x01, effect_type, 0x02, speed, 0x03, 0,
                  0x04, 0, 0x05, 0x02, 0x06, 0x00])
    blob += bytes([len(colors)]) + b''.join(bytes(c) for c in colors)
    return blob + bytes([len(codes)]) + b''.join(struct.pack('<H', c) for c in codes)


@pytest.fixture(name="device")
def fixture_device(monkeypatch, tmp_path):
    """Fake device: records what would be sent instead of calling ioctl."""
    sent = {"brightness": None}
    fake = tmp_path / "hidraw0"
    fake.touch()
    monkeypatch.setattr(hid_preview, "find_spectrum_device", lambda: str(fake))
    monkeypatch.setattr(hid_preview, "get_profile", lambda dev: 2)
    monkeypatch.setattr(hid_preview, "get_brightness", lambda dev: sent["current"])
    monkeypatch.setattr(hid_preview, "set_brightness",
                        lambda dev, level: sent.update(brightness=level))
    monkeypatch.setattr(hid_preview, "send_effects",
                        lambda dev, profile, effects: sent.update(profile=profile,
                                                                  effects=effects))
    sent["current"] = 5
    return sent


def test_static_keys_group_by_color_with_legacy_encoding(device):
    red, blue = (255, 0, 0), (0, 0, 255)
    assert hid_preview.send_static_keys({0x01: red, 0x02: blue, 0x03: red})
    assert device["profile"] == 2
    assert device["effects"] == [
        _legacy_effect(1, 11, 0, [red], [0x01, 0x03]),
        _legacy_effect(2, 11, 0, [blue], [0x02]),
    ]


def test_effect_groups_use_effect_type_and_speed(device):
    assert hid_preview.send_effect_groups([("rain", 3, [(1, 2, 3)], [0x10])])
    assert device["effects"] == [_legacy_effect(1, 7, 3, [(1, 2, 3)], [0x10])]


def test_unknown_effect_falls_back_to_static(device):
    hid_preview.send_effect_groups([("bogus", 0, [(1, 2, 3)], [0x10])])
    assert device["effects"][0][3] == 11


def test_brightness_raised_only_when_off(device):
    hid_preview.send_static_keys({0x01: (1, 1, 1)})
    assert device["brightness"] is None
    device["current"] = 0
    hid_preview.send_static_keys({0x01: (1, 1, 1)})
    assert device["brightness"] == hid_preview.DEFAULT_BRIGHTNESS


def test_returns_false_without_device(monkeypatch):
    monkeypatch.setattr(hid_preview, "find_spectrum_device", lambda: None)
    assert hid_preview.send_static_keys({0x01: (1, 1, 1)}) is False
