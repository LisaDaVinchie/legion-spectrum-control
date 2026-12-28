from effects.builder import (
    DIRECTIONS,
    build_effect,
    send_effects,
)

from models.base import KeyboardModel

from utils.protocol_operations import get_profile
# ---------------------------------------------------------------------------
# Effect types
# ---------------------------------------------------------------------------
EFFECTS = {
    'screw-rainbow': 1,
    'rainbow-wave':  2,
    'color-change':  3,
    'color-pulse':   4,
    'color-wave':    5,
    'smooth':        6,
    'rain':          7,
    'ripple':        8,
    'audio-bounce':  9,
    'audio-ripple':  10,
    'static':        11,
    'type':          12,
}

# Effects that need a speed parameter
EFFECTS_WITH_SPEED = {
    'screw-rainbow', 'rainbow-wave', 'color-change', 'color-pulse',
    'color-wave', 'smooth', 'rain', 'ripple', 'type',
}

# Effects that use direction
EFFECTS_WITH_DIRECTION = {'color-wave', 'rainbow-wave'}

# Effects that use clockwise
EFFECTS_WITH_CLOCKWISE = {'screw-rainbow'}

# ---------------------------------------------------------------------------
# High-level commands
# ---------------------------------------------------------------------------
def resolve_zone_keys(model: KeyboardModel, zone_name: str) -> list[int]:
    """Resolve a zone name, or comma-separated zone names, to keycodes."""
    zones = model.zone_codes
    if zone_name in zones:
        return zones[zone_name]
    # Allow comma-separated zone names: "keyboard,logo"
    keys = []
    for z in zone_name.split(','):
        z = z.strip()
        if z in zones:
            keys.extend(zones[z])
        else:
            raise ValueError(f"Unknown zone: {z}. Valid for {model.display_name}: "
                             f"{', '.join(zones)}")
    return keys


def parse_color(s):
    """Parse a color string: 'R,G,B' or '#RRGGBB' or a named color."""
    named = {
        'white':   (255, 255, 255),
        'red':     (255, 0, 0),
        'green':   (0, 255, 0),
        'blue':    (0, 0, 255),
        'cyan':    (0, 255, 255),
        'magenta': (255, 0, 255),
        'yellow':  (255, 255, 0),
        'orange':  (255, 128, 0),
        'purple':  (128, 0, 255),
        'pink':    (255, 64, 128),
        'off':     (0, 0, 0),
        'black':   (0, 0, 0),
    }
    s = s.strip().lower()
    if s in named:
        return named[s]
    if s.startswith('#') and len(s) == 7:
        return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))
    # Bare 6-char hex without # prefix
    if len(s) == 6 and all(c in '0123456789abcdef' for c in s):
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    parts = s.split(',')
    if len(parts) == 3:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    raise ValueError(f"Invalid color: {s}. Use name, R,G,B, or #RRGGBB")


def parse_zone_spec(spec: str) -> tuple:
    """'zone:effect[:color1,color2[:speed]]' as a cmd_multi zone spec.

    Returns (zone, effect, colors, speed, direction, clockwise) with no
    direction or rotation. Raises ValueError for a malformed spec, an
    unknown effect or an invalid color.
    """
    parts = spec.split(':')
    if len(parts) < 2:
        raise ValueError(f"Invalid spec: {spec}. Use zone:effect[:color1,color2]")
    zone_name, effect_name = parts[0].lower(), parts[1].lower()
    if effect_name not in EFFECTS:
        raise ValueError(f"Unknown effect: {effect_name}")
    colors = []
    if len(parts) >= 3 and parts[2]:
        colors = [parse_color(c) for c in parts[2].split(',')]
    speed = int(parts[3]) if len(parts) >= 4 else 2
    return (zone_name, effect_name, colors, speed, 0, 0)


ROTATIONS = {'--cw': 1, '--ccw': 2}


def parse_preset_args(args: list[str], zones) -> tuple:
    """'EFFECT [ZONES] [COLORS] [--speed N] [--dir DIR] [--cw|--ccw]' as values.

    zones: the model's zone names. Returns (effect, zone names, colors,
    speed, direction, clockwise); the zones default to ['all']. Raises
    ValueError for an unknown effect, direction or argument.
    """
    if not args:
        raise ValueError("Usage: preset EFFECT [ZONES] [COLORS] [--speed 1-3] "
                         "[--dir up|down|left|right] [--cw|--ccw]")
    effect = args[0].lower()
    if effect not in EFFECTS:
        raise ValueError(f"Unknown effect: {effect}. Valid: {', '.join(EFFECTS)}")
    target, colors, speed, direction, clockwise = [], [], 2, 0, 0
    rest = iter(args[1:])
    for arg in rest:
        word = arg.lower()
        if word in ('--speed', '--dir'):
            value = next(rest, None)
            if value is None:
                raise ValueError(f"{word} needs a value")
            if word == '--speed':
                speed = int(value)
            elif value.lower() in DIRECTIONS:
                direction = DIRECTIONS[value.lower()]
            else:
                raise ValueError(f"Unknown direction: {value}. Valid: {', '.join(DIRECTIONS)}")
        elif word in ROTATIONS:
            clockwise = ROTATIONS[word]
        elif all(part.strip() in zones for part in word.split(',')):
            target.append(word)
        else:
            colors.extend(_parse_color_list(arg))
    return effect, target or ['all'], colors, speed, direction, clockwise


def _parse_color_list(word: str) -> list:
    """One color ('255,0,0', '#ff8800', 'red') or a comma list ('red,blue')."""
    try:
        return [parse_color(word)]
    except ValueError:
        pass
    try:
        return [parse_color(part) for part in word.split(',')]
    except ValueError:
        raise ValueError(f"Unknown argument: {word}") from None


def cmd_preset(dev, model, name, zones, colors, *,  # pylint: disable=too-many-arguments
               speed=2, direction=0, clockwise=0):
    """Apply a named effect preset to the given zones."""
    profile = get_profile(dev)

    if name not in EFFECTS:
        raise ValueError(f"Unknown effect: {name}. Valid: {', '.join(EFFECTS.keys())}")
    etype = EFFECTS[name]

    effects = []
    effect_no = 1

    for zone_name in zones:
        keys = resolve_zone_keys(model, zone_name)
        zone_colors = colors if colors else []
        # For static with no color specified, default white
        if name == 'static' and not zone_colors:
            zone_colors = [(255, 255, 255)]
        effects.append(build_effect(
            effect_no, etype, zone_colors, keys,
            speed=speed, direction=direction, clockwise=clockwise,
        ))
        effect_no += 1

    send_effects(dev, profile, effects)


def _check_supported(model: KeyboardModel, zone_specs: list[tuple]) -> None:
    """Raise ValueError if the model's firmware cannot run one of cmd_multi's zone specs."""
    for _zone, name, colors, *_ in zone_specs:
        if name in model.unsupported_effects:
            raise ValueError(f"The {model.display_name} keyboard cannot run '{name}'")
        limit = model.max_colors.get(name)
        if limit is not None and len(colors) > limit:
            raise ValueError(f"'{name}' takes at most {limit} colors on the "
                             f"{model.display_name} keyboard, got {len(colors)}")


def cmd_multi(dev, model, zone_specs):
    """Apply different effects/colors to different zones at once.
    zone_specs is a list of (zone, effect_name, colors, speed, direction, clockwise).
    Raises ValueError, before any write, for an effect or a number of colors
    the model cannot run.
    """
    _check_supported(model, zone_specs)
    profile = get_profile(dev)
    effects = []
    effect_no = 1

    for zone_name, ename, colors, speed, direction, clockwise in zone_specs:
        etype = EFFECTS[ename]
        keys = resolve_zone_keys(model, zone_name)
        effects.append(build_effect(
            effect_no, etype, colors, keys,
            speed=speed, direction=direction, clockwise=clockwise,
        ))
        effect_no += 1

    send_effects(dev, profile, effects)


def cmd_keys(dev, key_colors):
    """Set individual keys to specific colors (everything else off).
    key_colors: dict of keycode -> (r, g, b)
    """
    profile = get_profile(dev)
    effects = []
    effect_no = 1

    # Group by color for efficiency
    color_groups = {}
    for kc, color in key_colors.items():
        color_groups.setdefault(color, []).append(kc)

    for color, keycodes in color_groups.items():
        effects.append(build_effect(
            effect_no, EFFECTS['static'], [color], keycodes,
        ))
        effect_no += 1

    send_effects(dev, profile, effects)
