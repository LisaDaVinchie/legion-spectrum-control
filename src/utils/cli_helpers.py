"""Helpers shared by the command-line interface."""

import sys

from models.base import KeyboardModel
from utils.hid_helpers import find_spectrum_device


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


def format_keymap(model: KeyboardModel, zones: dict[str, list[int]]) -> str:
    """Render the key names, key groups and zones of a model as text."""
    lines = ["KEY NAMES:"]
    for key in sorted(model.keys, key=lambda k: k.code):
        lines.append(f"  {key.name:15s} 0x{key.code:04x}")
    lines += ["", "KEY GROUPS:"]
    for name, members in model.groups.items():
        lines.append(f"  {name:15s} {', '.join(members)}")
    lines += ["", "ZONES:"]
    for name, codes in zones.items():
        lines.append(f"  {name:15s} {len(codes)} keys")
    return '\n'.join(lines)


def open_device():
    """Open the Spectrum hidraw device, or exit if it is not present."""
    devpath = find_spectrum_device()
    if not devpath:
        print("ERROR: Spectrum device not found (048d:c197)")
        sys.exit(1)
    return open(devpath, 'rb+', buffering=0)  # pylint: disable=consider-using-with
