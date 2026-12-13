"""Helpers shared by the command-line interface."""

from models.base import KeyboardModel


def resolve_key(name: str, model: KeyboardModel) -> list[int]:
    """Resolve a key name, group name or hex keycode to a list of keycodes."""
    name = name.lower().strip()
    if name in model.groups:
        return model.resolve_group(name)
    if name in model.by_name:
        return [model.by_name[name].code]
    if name.startswith('0x'):
        return [int(name, 16)]
    raise ValueError(f"Unknown key: {name}. Use 'keymap' to see available names.")


def format_keymap(model: KeyboardModel) -> str:
    """Render the key names, key groups and zones of a model as text."""
    lines = [f"MODEL: {model.display_name} (PID {model.pid})", "", "KEY NAMES:"]
    for key in sorted(model.keys, key=lambda k: k.code):
        lines.append(f"  {key.name:15s} 0x{key.code:04x}")
    lines += ["", "KEY GROUPS:"]
    for name, members in model.groups.items():
        lines.append(f"  {name:15s} {', '.join(members)}")
    lines += ["", "ZONES:"]
    for name, codes in model.zone_codes.items():
        lines.append(f"  {name:15s} {len(codes)} keys")
    return '\n'.join(lines)


def open_device(path: str):
    """Open a Spectrum hidraw node for unbuffered feature reports."""
    return open(path, 'rb+', buffering=0)  # pylint: disable=consider-using-with
