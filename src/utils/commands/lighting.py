"""What a command puts on each zone, for the web page's drawing of the keyboard.

The page shows the effect a command started. It gets it from here, parsed by
the code that drives the hardware, instead of keeping its own preset table.
"""

from effects.commands import parse_zone_spec
from effects.presets import PRESET_SPECS


def lighting_of(command: str) -> list[dict] | None:
    """The effects a command that has run set, one per zone and JSON-ready.

    None when it leaves the lighting effect as it was ('status', 'brightness
    5', ...).
    """
    words = command.split()
    name = words[0].lower() if words else ''
    if name == 'multi':
        specs = [parse_zone_spec(word) for word in words[1:]]
    elif name in PRESET_SPECS:
        specs = PRESET_SPECS[name]
    else:
        return None
    return [
        {'zone': zone, 'effect': effect, 'colors': [list(color) for color in colors],
         'speed': speed, 'direction': direction, 'clockwise': clockwise}
        for zone, effect, colors, speed, direction, clockwise in specs
    ]
