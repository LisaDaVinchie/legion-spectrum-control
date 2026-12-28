#!/usr/bin/env python3
"""
Lenovo Legion Gen 10 Spectrum Keyboard/Accent Lighting Controller
Based on LenovoLegionToolkit's SpectrumKeyboardBacklightController protocol.

Protocol: HID Feature Reports (960 bytes) via 048d:c197 (ITE 8258).
Header format: [0x07, operation_type, size_lo, 0x03]

Zones:
  keyboard  - 101 per-key LEDs on the keyboard
  perimeter - 28 accent LEDs around the chassis edges (front, sides, rear)
  logo      - 1 LED behind the "LEGION" text on the lid
  all       - everything (key 0x0065)

The lighting commands run on a SpectrumBackend (utils.commands): in-process
as root, otherwise through spectrum-daemon, so they need no sudo once the
daemon is installed. profile, default and info use protocol operations the
daemon does not offer, so they drive the device directly and need root.
"""

import os
import sys

from models.registry import UnknownModelError, get_model_for_detected_pid
from utils.backend import DeviceNotFoundError
from utils.checks import get_info
from utils.cli_helpers import format_keymap, open_device
from utils.commands import BACKENDS, create_backend, resolve_backend_kind, run_words
from utils.hid_helpers import detect_spectrum_device
from utils.protocol_operations import set_profile, set_profile_default

DIRECT_COMMANDS = ('profile', 'default', 'info')
BACKEND_OPTION = '--backend'


# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------
def print_usage():
    """Print the command reference."""
    print("""Lenovo Legion Gen 10 Spectrum Lighting Controller

BASIC CONTROLS:
  status                          Show brightness, profile, logo
  off                             All lights off (brightness 0)
  on                              Restore brightness to 3
  brightness N                    Set brightness 0-9
  profile N                       Switch profile 0-6
  default N                       Reset profile N to factory default
  logo on|off                     Toggle LEGION lid logo
  info                            Device info + key layout

PRESETS (apply to zones):
  preset EFFECT [ZONES] [COLORS] [--speed 1-3] [--dir up|down|left|right]

  Effects: static, rainbow-wave, screw-rainbow, color-change, color-pulse,
           color-wave, smooth, rain, ripple, type
           (24-zone keyboards cannot run rain, ripple and type)
  Zones:   keyboard, perimeter, logo, all (default: all)
  Colors:  white, red, green, blue, cyan, magenta, yellow, orange, purple,
           pink, off, #RRGGBB, or R,G,B

  Examples:
    preset static keyboard white                  White keyboard only
    preset static keyboard white perimeter off    White keys, no edge lights
    preset rainbow-wave all --speed 2             Rainbow wave everything
    preset color-pulse keyboard red,blue          Pulse between red and blue
    preset static keyboard #FF8800               Orange keyboard

MULTI-ZONE (different effects per zone in one command):
  multi zone1:effect:color zone2:effect:color ...

  Examples:
    multi keyboard:static:white perimeter:static:off
    multi keyboard:static:white perimeter:color-wave:red,blue logo:static:off
    multi keyboard:rain:cyan perimeter:rainbow-wave

PER-KEY CONTROL:
  keys KEYCODE:COLOR [KEYCODE:COLOR ...]

  Keycodes are hex (0x0001) or the key names from 'keymap'.
  Examples:
    keys 0x0001:red 0x0002:blue 0x0003:green
    keys esc:red wasd:green

  keymap                          Print all keycodes and their names

QUICK PRESETS:
  white                           White keyboard, no perimeter
  rgb                             Rainbow wave on everything
  stealth                         All lights completely off
  lava                            Red to amber wave on the keyboard

BACKEND (optional, before the command):
  --backend auto|local|dbus       local: drive the device directly (needs root);
                                  dbus: ask spectrum-daemon (no root);
                                  auto (default): local as root, dbus otherwise.
  profile, default and info always drive the device directly (root).
""")


def split_backend_option(args: list[str]) -> tuple[str, list[str]]:
    """(backend choice, remaining words) from a leading '--backend NAME'."""
    if args[:1] == [BACKEND_OPTION]:
        if len(args) < 2 or args[1] not in BACKENDS:
            raise ValueError(f"{BACKEND_OPTION} takes one of: {', '.join(BACKENDS)}")
        return args[1], args[2:]
    return 'auto', args


def run_on_backend(choice: str, words: list[str]) -> int:
    """Run a lighting command on the chosen backend; return the exit status."""
    backend = create_backend(resolve_backend_kind(choice, os.geteuid()))
    try:
        print(run_words(backend, words))
        return 0
    except (ValueError, DeviceNotFoundError, UnknownModelError, OSError) as e:
        print(f"ERROR: {e}")
        if str(e).startswith("Unknown command"):
            print("Run with no arguments for help.")
        return 1
    finally:
        backend.close()


def run_direct(cmd: str, args: list[str]) -> int:
    """Run profile, default or info on the device itself; return the exit status."""
    if os.geteuid() != 0:
        print(f"ERROR: '{cmd}' drives the device directly and needs root: "
              f"sudo spectrum-ctl {cmd} {' '.join(args)}".rstrip())
        return 1
    device = detect_spectrum_device()
    if device is None:
        print(f"ERROR: {DeviceNotFoundError()}")
        return 1
    try:
        model = get_model_for_detected_pid(device.pid)
        with open_device(device.path) as dev:
            if cmd == 'info':
                get_info(dev, model)
                return 0
            if len(args) != 1:
                raise ValueError(f"Usage: {cmd} N")
            n = int(args[0])
            if cmd == 'profile':
                set_profile(dev, n)
                print(f"Profile: {n}")
            else:
                set_profile_default(dev, n)
                print(f"Profile {n} reset to default")
            return 0
    except (ValueError, UnknownModelError, OSError) as e:
        print(f"ERROR: {e}")
        return 1


def print_keymap() -> int:
    """Print the detected model's key names, groups and zones (no device access)."""
    device = detect_spectrum_device()
    try:
        model = get_model_for_detected_pid(device.pid if device else None)
    except UnknownModelError as e:
        print(f"ERROR: {e}")
        return 1
    print(format_keymap(model))
    return 0


def main(argv=None) -> int:
    """Run one spectrum-ctl command from argv (default: sys.argv[1:]).

    Returns the exit status; the console script passes it to sys.exit().
    """
    args = sys.argv[1:] if argv is None else argv
    try:
        choice, words = split_backend_option(args)
    except ValueError as e:
        print(f"ERROR: {e}")
        return 1
    if not words:
        print_usage()
        return 0
    cmd = words[0].lower()
    if cmd == 'keymap':
        return print_keymap()
    if cmd in DIRECT_COMMANDS:
        return run_direct(cmd, words[1:])
    return run_on_backend(choice, words)


if __name__ == '__main__':
    sys.exit(main())
