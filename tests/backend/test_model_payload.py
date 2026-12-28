"""Tests for the keyboard model JSON the web UI is drawn from."""

import json

import pytest

from models.base import ZONE_KEYBOARD, Key, KeyboardModel
from models.legion_pro7_16iax10h import MODEL as PRO7
from models.registry import ENV_OVERRIDE_VAR, UnknownModelError
from utils.hid_helpers import SpectrumDevice
from utils.backend import model_payload as mp


def test_payload_lists_zones_without_the_all_pseudo_zone():
    assert mp.model_payload(PRO7)['zones'] == ['keyboard', 'perimeter', 'logo']


def test_payload_keys_carry_layout_and_labels():
    payload = mp.model_payload(PRO7)
    esc = next(k for k in payload['keys'] if k['name'] == 'esc')
    assert esc == {'name': 'esc', 'label': 'Esc', 'code': 0x0001, 'zone': 'keyboard',
                   'col': 1, 'col_span': 4, 'row': 1, 'row_span': 1}
    assert len(payload['keys']) == len(PRO7.keys)
    json.dumps(payload)  # must be JSON-serialisable as is


def test_per_key_model_has_no_backdrop():
    assert mp.model_payload(PRO7)['backdrop'] is None


def test_per_key_model_runs_every_effect():
    assert mp.model_payload(PRO7)['unsupported_effects'] == []
    assert mp.model_payload(PRO7)['narrow_color_wave'] is False


def test_label_defaults_to_name():
    key = Key("z1", 0x0001, ZONE_KEYBOARD, col=1, col_span=1, row=1, row_span=1)
    model = KeyboardModel(pid="X", display_name="X", keys=[key])
    assert mp.model_payload(model)['keys'][0]['label'] == "z1"


def test_detected_model_uses_the_device_pid(monkeypatch):
    monkeypatch.delenv(ENV_OVERRIDE_VAR, raising=False)
    monkeypatch.setattr(mp, "detect_spectrum_device",
                        lambda: SpectrumDevice('/dev/hidraw9', 'C197'))
    assert mp.detected_model() is PRO7


def test_detected_model_without_device_raises(monkeypatch):
    monkeypatch.delenv(ENV_OVERRIDE_VAR, raising=False)
    monkeypatch.setattr(mp, "detect_spectrum_device", lambda: None)
    with pytest.raises(UnknownModelError):
        mp.detected_model()
