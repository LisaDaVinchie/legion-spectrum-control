"""The spectrum-ctl commands the page sends to POST /api, run on a SpectrumBackend.

The page speaks a subset of the CLI's syntax ('white', 'brightness 5',
'logo on', 'multi keyboard:rain:cyan', 'status'). Each command maps to one
typed backend call, so nothing the page sends reaches a shell or a
subprocess. Every function returns the line the page shows in its toast;
'status' keeps the CLI's 'Key: value' lines, which the page parses.
"""

from effects.commands import parse_zone_spec
from effects.presets import PRESETS
from utils.backend import MAX_BRIGHTNESS, SpectrumBackend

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


def _preset(name: str):
    return lambda backend, _args: backend.apply_preset(name)


COMMANDS = {
    'status': _status,
    'brightness': _brightness,
    'logo': _logo,
    'multi': _multi,
    **{name: _preset(name) for name in PRESETS},
}


def run_command(backend: SpectrumBackend, command: str) -> str:
    """Run one page command on backend; return the text to show.

    Raises ValueError for an empty, unknown or malformed command, plus
    whatever the backend raises.
    """
    words = command.split()
    if not words:
        raise ValueError("Empty command")
    handler = COMMANDS.get(words[0].lower())
    if handler is None:
        raise ValueError(f"Unknown command: {words[0]}. Valid: {', '.join(COMMANDS)}")
    return handler(backend, words[1:])
