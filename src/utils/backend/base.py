"""The hardware operations the user interfaces need, behind one interface.

The web server talks to a SpectrumBackend instead of to sysfs and hidraw
directly, so the same request handler can drive the hardware in-process
(LocalBackend, which needs root) or through a privileged service.

Every method takes typed arguments: no command string ever reaches a shell
or a subprocess, which matters once the implementation runs as root.
"""

from abc import ABC, abstractmethod

RGB = tuple[int, int, int]
# (effect name, speed, colors, keycodes), as effects.builder encodes them.
EffectGroup = tuple[str, int, list[RGB], list[int]]
# (zone, effect name, colors, speed, direction, clockwise), as
# effects.commands.cmd_multi takes them.
ZoneSpec = tuple[str, str, list[RGB], int, int, int]

MAX_BRIGHTNESS = 9


class DeviceNotFoundError(Exception):
    """No Spectrum controller is attached."""

    def __init__(self):
        super().__init__("Spectrum device not found (048d, ITE 8258)")


class SpectrumBackend(ABC):
    """Reads and writes the Spectrum keyboard and the platform LEDs.

    Methods that talk to the controller raise DeviceNotFoundError without a
    device, models.registry.UnknownModelError for an unsupported one, and
    ValueError for arguments the model cannot take.
    """

    @abstractmethod
    def model(self) -> dict:
        """JSON-ready layout of the attached keyboard model."""

    @abstractmethod
    def sensors(self) -> dict:
        """Platform LED levels, platform profile, fan speeds and temperatures."""

    @abstractmethod
    def device_status(self) -> dict:
        """{'brightness': 0-9, 'profile': int, 'logo': bool, or None without a logo}."""

    @abstractmethod
    def set_led(self, name: str, value: int) -> bool:
        """Set a platform LED's brightness; False for an unknown LED or a failed write."""

    @abstractmethod
    def send_static_keys(self, key_colors: dict[int, RGB]) -> bool:
        """Light each keycode with a static color; False without a device."""

    @abstractmethod
    def send_effect_groups(self, groups: list[EffectGroup]) -> bool:
        """Send effect groups in one report; False without a device."""

    @abstractmethod
    def apply_preset(self, name: str) -> str:
        """Apply a quick preset (effects.presets.PRESETS); return what it did."""

    @abstractmethod
    def apply_zone_effects(self, specs: list[ZoneSpec]) -> None:
        """Apply one effect per zone in one report, raising brightness from 0."""

    @abstractmethod
    def set_brightness(self, level: int) -> None:
        """Set the keyboard brightness, 0 to MAX_BRIGHTNESS."""

    @abstractmethod
    def set_logo(self, on: bool) -> None:
        """Switch the lid logo on or off; ValueError on a model without one."""

    def close(self) -> None:
        """Release connections or threads; the default holds none."""
