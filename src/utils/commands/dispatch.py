"""The spectrum-ctl commands, run on a SpectrumBackend.

spectrum-ctl runs them from its arguments, and the web page sends them to
POST /api ('white', 'brightness 5', 'logo on', 'multi keyboard:rain:cyan',
'status'). Each command maps to typed backend calls, so nothing reaches a
shell or a subprocess. Every function returns the line to show (printed,
or the page's toast); 'status' keeps the 'Key: value' lines the page
parses. 'preset' and 'keys' resolve zone and key names with the model the
backend reports.
"""

from effects.commands import parse_color, parse_preset_args, parse_zone_spec
from effects.presets import PRESETS, WHITE
from models.base import KeyboardModel
from models.registry import get_model
from utils.backend import MAX_BRIGHTNESS, DeviceNotFoundError, SpectrumBackend
from utils.cli_helpers import resolve_key

TRUE_WORDS = ('on', '1', 'true', 'yes')


def _status(backend: SpectrumBackend, _args: list[str]) -> str:
    state = backend.device_status()
    lines = [f"Brightness: {state['brightness']}/{MAX_BRIGHTNESS}",
             f"Profile:    {state['profile']}"]
    if state['logo'] is not None:
        lines.append(f"Logo:       {'on' if state['logo'] else 'off'}")
    return '\n'.join(lines)


def _brightness(backend: SpectrumBackend, args: list[str]) -> str:
    if len(args) != 1:
        raise ValueError(f"Usage: brightness 0-{MAX_BRIGHTNESS}")
    level = int(args[0])
    backend.set_brightness(level)
    return f"Brightness: {level}"


def _logo(backend: SpectrumBackend, args: list[str]) -> str:
    if len(args) != 1:
        raise ValueError("Usage: logo on|off")
    on = args[0].lower() in TRUE_WORDS
    backend.set_logo(on)
    return f"Logo: {'on' if on else 'off'}"


def _multi(backend: SpectrumBackend, args: list[str]) -> str:
    specs = [parse_zone_spec(arg) for arg in args]
    if not specs:
        raise ValueError("Usage: multi zone:effect[:color1,color2[:speed]] ...")
    backend.apply_zone_effects(specs)
    return f"Applied effects to: {', '.join(spec[0] for spec in specs)}"


def _model_of(backend: SpectrumBackend) -> KeyboardModel:
    return get_model(backend.model()['pid'])


def _effect_preset(backend: SpectrumBackend, args: list[str]) -> str:
    effect, zones, colors, speed, direction, clockwise = parse_preset_args(
        args, _model_of(backend).zone_codes)
    if effect == 'static' and not colors:
        colors = [WHITE]
    backend.apply_zone_effects(
        [(zone, effect, colors, speed, direction, clockwise) for zone in zones])
    return f"{effect} on {', '.join(zones)}"


def _keys(backend: SpectrumBackend, args: list[str]) -> str:
    if not args:
        raise ValueError("Usage: keys KEY:COLOR [KEY:COLOR ...]")
    model = _model_of(backend)
    key_colors = {}
    for arg in args:
        parts = arg.split(':')
        if len(parts) != 2:
            raise ValueError(f"Invalid: {arg}. Use KEY:COLOR (e.g. wasd:red)")
        color = parse_color(parts[1])
        for code in resolve_key(parts[0], model):
            key_colors[code] = color
    if not backend.send_static_keys(key_colors):
        raise DeviceNotFoundError()
    return f"Set {len(key_colors)} individual keys"


def _quick_preset(name: str):
    return lambda backend, _args: backend.apply_preset(name)


COMMANDS = {
    'status': _status,
    'brightness': _brightness,
    'logo': _logo,
    'multi': _multi,
    'preset': _effect_preset,
    'keys': _keys,
    **{name: _quick_preset(name) for name in PRESETS},
}


def run_command(backend: SpectrumBackend, command: str) -> str:
    """Run one command line (the page's form) on backend; see run_words."""
    return run_words(backend, command.split())


def run_words(backend: SpectrumBackend, words: list[str]) -> str:
    """Run one command, already split into words, on backend; return the text to show.

    Raises ValueError for an empty, unknown or malformed command, plus
    whatever the backend raises.
    """
    if not words:
        raise ValueError("Empty command")
    handler = COMMANDS.get(words[0].lower())
    if handler is None:
        raise ValueError(f"Unknown command: {words[0]}. Valid: {', '.join(COMMANDS)}")
    return handler(backend, words[1:])
