"""Fixtures shared by the web tests."""

import pytest

from utils.backend import SpectrumBackend


class FakeBackend(SpectrumBackend):  # pylint: disable=too-many-public-methods
    """Records every write; behaviour is set through attributes."""

    def __init__(self):
        self.calls = []
        self.pid = "C197"
        self.model_error = None
        self.raise_error = None
        self.status = {"brightness": 5, "profile": 2, "logo": True}

    def _record(self, name, *args):
        self.calls.append((name, *args))
        if self.raise_error:
            raise self.raise_error

    def model(self):
        if self.model_error:
            raise self.model_error
        return {"pid": self.pid}

    def sensors(self):
        return {"ylogo": 1, "profile": "quiet"}

    def device_status(self):
        self._record("device_status")
        return self.status

    def set_led(self, name, value):
        self._record("set_led", name, value)
        return name == "ylogo"

    def send_static_keys(self, key_colors):
        self._record("send_static_keys", key_colors)
        return True

    def send_effect_groups(self, groups):
        self._record("send_effect_groups", groups)
        return True

    def apply_preset(self, name):
        self._record("apply_preset", name)
        return f"{name} applied"

    def apply_zone_effects(self, specs):
        self._record("apply_zone_effects", specs)

    def set_brightness(self, level):
        self._record("set_brightness", level)

    def set_logo(self, on):
        self._record("set_logo", on)


@pytest.fixture(name="backend")
def fixture_backend():
    """A FakeBackend with a logo and no recorded calls."""
    return FakeBackend()
