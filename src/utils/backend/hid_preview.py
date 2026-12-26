"""Direct HID writes for live previews and key groups (no subprocess spawn).

Built on the same protocol helpers as the CLI, so the web server and the
CLI encode effects identically. The device is opened and closed on every
call, as the CLI does, for reliability; a lock serialises concurrent
requests from the HTTP server threads.
"""

import threading

from effects.builder import build_effect, send_effects
from effects.commands import EFFECTS
from utils.hid_helpers import find_spectrum_device
from utils.protocol_operations import get_brightness, get_profile, set_brightness

DEFAULT_BRIGHTNESS = 3

# Shared by every in-process device operation, so requests never interleave.
HID_LOCK = threading.Lock()


def send_effect_groups(groups):
    """Send effect groups to the device in one report.

    Each group is (effect_name, speed, colors, keycodes); an unknown effect
    name falls back to 'static'. If the backlight is off, brightness is
    raised to DEFAULT_BRIGHTNESS, as the CLI does.
    Returns False when no Spectrum device is present.
    """
    with HID_LOCK:
        path = find_spectrum_device()
        if not path:
            return False
        with open(path, 'rb+', buffering=0) as dev:
            profile = get_profile(dev)
            if get_brightness(dev) == 0:
                set_brightness(dev, DEFAULT_BRIGHTNESS)
            effects = [
                build_effect(effect_no, EFFECTS.get(name, EFFECTS['static']),
                             colors, codes, speed=speed)
                for effect_no, (name, speed, colors, codes) in enumerate(groups, start=1)
            ]
            send_effects(dev, profile, effects)
        return True


def send_static_keys(key_color_map):
    """Set per-key static colors: {keycode: (r, g, b)}.

    Keys sharing a color are sent as one effect group.
    """
    codes_by_color = {}
    for code, color in key_color_map.items():
        codes_by_color.setdefault(tuple(color), []).append(code)
    return send_effect_groups(
        [('static', 0, [color], codes) for color, codes in codes_by_color.items()]
    )
