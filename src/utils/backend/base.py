"""The hardware operations the user interfaces need, behind one interface.

The web server talks to a SpectrumBackend instead of to sysfs and hidraw
directly, so the same request handler can drive the hardware in-process
(LocalBackend, which needs root) or through a privileged service.
"""

from abc import ABC, abstractmethod

RGB = tuple[int, int, int]
# (effect name, speed, colors, keycodes), as effects.builder encodes them.
EffectGroup = tuple[str, int, list[RGB], list[int]]


class SpectrumBackend(ABC):
    """Reads and writes the Spectrum keyboard and the platform LEDs."""

    @abstractmethod
    def model(self) -> dict:
        """JSON-ready layout of the attached keyboard model.

        Raises models.registry.UnknownModelError when no model is found.
        """

    @abstractmethod
    def sensors(self) -> dict:
        """Platform LED levels, platform profile, fan speeds and temperatures."""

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
    def run_command(self, args: list[str]) -> tuple[bool, str]:
        """Run a spectrum-ctl command; return (succeeded, output)."""
