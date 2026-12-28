"""What a command puts on the keyboard, for the web page's drawing of it.

The page shows the effect a command started. It gets it from here, parsed by
the code that drives the hardware, instead of keeping its own preset table.
"""

from effects.commands import parse_zone_spec
from effects.presets import PRESET_SPECS, lava_wave
from models.base import ZONE_KEYBOARD
from models.registry import get_model
from utils.backend import SpectrumBackend


def lighting_of(backend: SpectrumBackend, command: str) -> list[dict] | None:
    """The effects a command that has run on backend set, JSON-ready.

    One per zone, or per group of keys, which then lists its keycodes as
    'keys'. None when the command leaves the lighting effect as it was
    ('status', 'brightness 5', ...).
    """
    words = command.split()
    name = words[0].lower() if words else ''
    if name == 'multi':
        return _zone_effects([parse_zone_spec(word) for word in words[1:]])
    if name == 'lava':
        groups = lava_wave(get_model(backend.model()['pid']))
        if groups:
            return [{**_effect(ZONE_KEYBOARD, effect, colors, speed), 'keys': codes}
                    for effect, speed, colors, codes in groups]
    if name in PRESET_SPECS:
        return _zone_effects(PRESET_SPECS[name])
    return None


def _zone_effects(specs) -> list[dict]:
    return [_effect(*spec) for spec in specs]


# The fields of one zone spec, in its order.
def _effect(zone, effect, colors, speed,  # pylint: disable=too-many-arguments,too-many-positional-arguments
            direction=0, clockwise=0) -> dict:
    return {'zone': zone, 'effect': effect, 'colors': [list(color) for color in colors],
            'speed': speed, 'direction': direction, 'clockwise': clockwise}
