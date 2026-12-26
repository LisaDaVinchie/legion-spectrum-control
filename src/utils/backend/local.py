"""SpectrumBackend that drives the hardware from this process (needs root)."""

from contextlib import contextmanager

from effects.commands import cmd_multi
from effects.presets import DEFAULT_BRIGHTNESS, PRESETS
from models.base import ZONE_LOGO
from models.registry import get_model_for_detected_pid
from utils import protocol_operations as ops
from utils.backend import hid_preview
from utils.backend.base import (
    MAX_BRIGHTNESS, RGB, DeviceNotFoundError, EffectGroup, SpectrumBackend, ZoneSpec,
)
from utils.backend.model_payload import detected_model, model_payload
from utils.backend.sysfs import read_sensors, write_led
from utils.cli_helpers import open_device
from utils.hid_helpers import detect_spectrum_device


@contextmanager
def open_spectrum():
    """Yield (open device, its KeyboardModel), holding the shared HID lock.

    Raises DeviceNotFoundError without a device and UnknownModelError for
    an unsupported one.
    """
    with hid_preview.HID_LOCK:
        device = detect_spectrum_device()
        if device is None:
            raise DeviceNotFoundError()
        model = get_model_for_detected_pid(device.pid)
        with open_device(device.path) as dev:
            yield dev, model


class LocalBackend(SpectrumBackend):
    """Reads sysfs and writes hidraw directly; needs root for the writes."""

    def model(self) -> dict:
        return model_payload(detected_model())

    def sensors(self) -> dict:
        return read_sensors()

    def device_status(self) -> dict:
        with open_spectrum() as (dev, model):
            return {
                'brightness': ops.get_brightness(dev),
                'profile': ops.get_profile(dev),
                'logo': ops.get_logo_status(dev) if ZONE_LOGO in model.zones else None,
            }

    def set_led(self, name: str, value: int) -> bool:
        return write_led(name, value)

    def send_static_keys(self, key_colors: dict[int, RGB]) -> bool:
        return hid_preview.send_static_keys(key_colors)

    def send_effect_groups(self, groups: list[EffectGroup]) -> bool:
        return hid_preview.send_effect_groups(groups)

    def apply_preset(self, name: str) -> str:
        preset = PRESETS.get(name)
        if preset is None:
            raise ValueError(f"Unknown preset: {name}. Valid: {', '.join(PRESETS)}")
        with open_spectrum() as (dev, model):
            return preset(dev, model)

    def apply_zone_effects(self, specs: list[ZoneSpec]) -> None:
        with open_spectrum() as (dev, model):
            cmd_multi(dev, model, specs)
            if ops.get_brightness(dev) == 0:
                ops.set_brightness(dev, DEFAULT_BRIGHTNESS)

    def set_brightness(self, level: int) -> None:
        if not 0 <= level <= MAX_BRIGHTNESS:
            raise ValueError(f"Brightness must be 0-{MAX_BRIGHTNESS}, got {level}")
        with open_spectrum() as (dev, _model):
            ops.set_brightness(dev, level)

    def set_logo(self, on: bool) -> None:
        with open_spectrum() as (dev, model):
            if ZONE_LOGO not in model.zones:
                raise ValueError(f"{model.display_name} has no lid logo LED")
            ops.set_logo_status(dev, on)
