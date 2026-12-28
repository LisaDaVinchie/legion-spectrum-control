"""Quick lighting presets shared by the CLI and the web UI.

Each preset lists the effect it wants per zone; zones the model does not
have (a 24-zone keyboard has no perimeter strip or lid logo) are skipped,
so every preset works on every registered model. Each returns a one-line
description of what it did, for the caller to show.
"""

from models.base import ZONE_KEYBOARD, ZONE_LOGO, ZONE_PERIMETER
from utils.protocol_operations import (
    get_brightness, get_profile, set_brightness, set_logo_status,
)
from effects.builder import build_effect, send_effects
from effects.commands import EFFECTS, cmd_multi
from effects.waves import full_wave

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DEFAULT_BRIGHTNESS = 3

# Lava on keyboards whose color-wave is narrow. Little green, as green LEDs
# look much brighter than red ones: dark red, orange, amber.
LAVA_COLORS = [(170, 0, 0), (255, 50, 0), (255, 120, 0)]
LAVA_WIDTH = 6
LAVA_SPEED = 2

# What each preset puts on every zone: (zone, effect, colors, speed, direction, clockwise).
# 'off' is absent: it only turns the brightness down.
PRESET_SPECS = {
    'white': [
        (ZONE_KEYBOARD, 'static', [WHITE], 0, 0, 0),
        (ZONE_PERIMETER, 'static', [BLACK], 0, 0, 0),
        (ZONE_LOGO, 'static', [BLACK], 0, 0, 0),
    ],
    'rgb': [
        (ZONE_KEYBOARD, 'rainbow-wave', [], 2, 4, 0),
        (ZONE_PERIMETER, 'rainbow-wave', [], 2, 4, 0),
        (ZONE_LOGO, 'color-pulse', [(128, 0, 255), (0, 128, 255)], 2, 0, 0),
    ],
    'stealth': [
        (ZONE_KEYBOARD, 'static', [BLACK], 0, 0, 0),
        (ZONE_PERIMETER, 'static', [BLACK], 0, 0, 0),
        (ZONE_LOGO, 'static', [BLACK], 0, 0, 0),
    ],
    'on': [
        (ZONE_KEYBOARD, 'static', [WHITE], 0, 0, 0),
        (ZONE_PERIMETER, 'static', [WHITE], 0, 0, 0),
        (ZONE_LOGO, 'static', [WHITE], 0, 0, 0),
    ],
    # Replaced by lava_wave() on models with a narrow color-wave.
    'lava': [
        (ZONE_KEYBOARD, 'color-wave', [(255, 0, 0), (255, 128, 0)], 2, 0, 0),
        (ZONE_PERIMETER, 'static', [BLACK], 0, 0, 0),
    ],
}


def lava_wave(model) -> list[tuple]:
    """The effect groups of lava on a model with a narrow color-wave; empty on others."""
    if not model.narrow_color_wave:
        return []
    return full_wave(model.zone_codes[ZONE_KEYBOARD], LAVA_COLORS, LAVA_WIDTH, LAVA_SPEED)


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


def white(dev, model) -> str:
    """White keyboard, every other zone off."""
    _apply(dev, model, PRESET_SPECS['white'])
    _ensure_visible(dev)
    return "White keyboard, other zones off"


def rgb(dev, model) -> str:
    """Rainbow wave on keyboard and perimeter, pulsing logo."""
    _apply(dev, model, PRESET_SPECS['rgb'])
    _set_logo(dev, model, True)
    _ensure_visible(dev)
    return "Rainbow wave on all zones"


def stealth(dev, model) -> str:
    """Every zone black, brightness 0, logo off."""
    _apply(dev, model, PRESET_SPECS['stealth'])
    set_brightness(dev, 0)
    _set_logo(dev, model, False)
    return "All lights off"


def lights_on(dev, model) -> str:
    """Every zone white at full brightness."""
    _apply(dev, model, PRESET_SPECS['on'])
    set_brightness(dev, 9)
    _set_logo(dev, model, True)
    return "All lights on: full white, max brightness"


def lights_off(dev) -> str:
    """Brightness 0; the effects stay stored on the device."""
    set_brightness(dev, 0)
    return "All lights off"


def lava(dev, model) -> str:
    """Red to amber wave across the keyboard, edge lights off."""
    groups = lava_wave(model)
    if groups:
        send_effects(dev, get_profile(dev), [
            build_effect(number, EFFECTS[effect], colors, codes, speed=speed)
            for number, (effect, speed, colors, codes) in enumerate(groups, start=1)])
    else:
        _apply(dev, model, PRESET_SPECS['lava'])
    _ensure_visible(dev)
    return "Lava wave on the keyboard"


# Preset command names, as spectrum-ctl and the web page spell them.
PRESETS = {
    'white': white,
    'rgb': rgb,
    'stealth': stealth,
    'lava': lava,
    'on': lights_on,
    'off': lambda dev, _model: lights_off(dev),
}
