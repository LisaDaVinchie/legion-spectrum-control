"""Quick lighting presets shared by the CLI and the web UI.

Each preset lists the effect it wants per zone; zones the model does not
have (a 24-zone keyboard has no perimeter strip or lid logo) are skipped,
so every preset works on every registered model.
"""

from models.base import ZONE_KEYBOARD, ZONE_LOGO, ZONE_PERIMETER
from utils.protocol_operations import (
    get_brightness, set_brightness, set_logo_status,
)
from effects.commands import cmd_multi

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DEFAULT_BRIGHTNESS = 3


def _apply(dev, model, specs):
    """Send the zone specs whose zone the model has."""
    cmd_multi(dev, model, [spec for spec in specs if spec[0] in model.zones])


def _set_logo(dev, model, on):
    """Toggle the lid logo, on models that have one."""
    if ZONE_LOGO in model.zones:
        set_logo_status(dev, on)


def _ensure_visible(dev):
    if get_brightness(dev) == 0:
        set_brightness(dev, DEFAULT_BRIGHTNESS)


def white(dev, model):
    """White keyboard, every other zone off."""
    _apply(dev, model, [
        (ZONE_KEYBOARD, 'static', [WHITE], 0, 0, 0),
        (ZONE_PERIMETER, 'static', [BLACK], 0, 0, 0),
        (ZONE_LOGO, 'static', [BLACK], 0, 0, 0),
    ])
    _ensure_visible(dev)
    print("White keyboard, other zones off")


def rgb(dev, model):
    """Rainbow wave on keyboard and perimeter, pulsing logo."""
    _apply(dev, model, [
        (ZONE_KEYBOARD, 'rainbow-wave', [], 2, 4, 0),
        (ZONE_PERIMETER, 'rainbow-wave', [], 2, 4, 0),
        (ZONE_LOGO, 'color-pulse', [(128, 0, 255), (0, 128, 255)], 2, 0, 0),
    ])
    _set_logo(dev, model, True)
    _ensure_visible(dev)
    print("Rainbow wave on all zones")


def stealth(dev, model):
    """Every zone black, brightness 0, logo off."""
    _apply(dev, model, [
        (ZONE_KEYBOARD, 'static', [BLACK], 0, 0, 0),
        (ZONE_PERIMETER, 'static', [BLACK], 0, 0, 0),
        (ZONE_LOGO, 'static', [BLACK], 0, 0, 0),
    ])
    set_brightness(dev, 0)
    _set_logo(dev, model, False)
    print("All lights off")


def lights_on(dev, model):
    """Every zone white at full brightness."""
    _apply(dev, model, [
        (ZONE_KEYBOARD, 'static', [WHITE], 0, 0, 0),
        (ZONE_PERIMETER, 'static', [WHITE], 0, 0, 0),
        (ZONE_LOGO, 'static', [WHITE], 0, 0, 0),
    ])
    set_brightness(dev, 9)
    _set_logo(dev, model, True)


def lights_off(dev):
    """Brightness 0; the effects stay stored on the device."""
    set_brightness(dev, 0)
