"""
Legion 5 Gen 10 15IRX10 — 24-zone RGB keyboard. USB product ID C195.

The keyboard has no per-key lighting: 24 zones, each addressed by one
keycode, 0x0001-0x0018 in order (zone n has code n + 1). Confirmed on the
author's laptop (0x0015 lights a zone, 0x0019 does not), and the same
numbering as Lenovo Legion Toolkit (SpectrumKeyboard24ZoneControl.xaml) and
legion-control-linux (048d:c195, LED ids 1..24).

LAYOUT: the zones are 24 equal-width, full-height vertical strips across
the whole keyboard, numbered left to right, so the zone grid is 24 x 1.
Photos of the laptop with one zone lit at a time agree with this, as do
the other tools that draw 24-zone Legion keyboards. In the photos a zone
shines from the front edge and fans out towards the function row, which is
how the web UI draws its light.

The web UI draws the physical keys under the strips (BACKDROP). Their
positions were estimated from the same photos, of a Spanish ISO keyboard:
other language versions have other labels, and ANSI ones a wider left Shift
and a flat Enter. The zones do not depend on it.

There is no perimeter strip and no lid logo, so the model has only the
'keyboard' zone and the CLI and web UI hide perimeter and logo controls.
"""

from .base import Backdrop, Key, KeyboardModel, KeyOutline, ZONE_KEYBOARD

ZONE_CODES = list(range(0x0001, 0x0019))

_KEYBOARD_KEYS = [
    Key(str(index), code, ZONE_KEYBOARD, col=index + 1, col_span=1, row=1, row_span=1)
    for index, code in enumerate(ZONE_CODES)
]

# Physical layout, in key units (1 = the pitch of the letter keys).
_UNIT = 100             # backdrop grid cells per key unit
_F_ROW_HEIGHT = 0.7     # the function row is lower than the others
_F_KEY = 0.893          # pitch of the evenly spaced function row
_PAD_LEFT = 14.4        # left edge of the number pad
_PAD_KEY = 0.83         # its keys are narrower than the letters
_ARROW_KEY = 1.1
_WIDTH = _PAD_LEFT + 4 * _PAD_KEY
_HEIGHT = _F_ROW_HEIGHT + 6


def _cells(start: float, size: float) -> tuple[int, int]:
    """(1-based first cell, cell count) of a length given in key units."""
    first, end = round(start * _UNIT), round((start + size) * _UNIT)
    return first + 1, end - first


def _outline(label: str, left: float, row: int, width: float, rows: int = 1) -> KeyOutline:
    """A key in row 0 (function row) to 6 (left, down and right arrows)."""
    top = 0 if row == 0 else _F_ROW_HEIGHT + row - 1
    height = _F_ROW_HEIGHT if row == 0 else rows
    return KeyOutline(label, *_cells(left, width), *_cells(top, height))


def _row(row: int, left: float, keys: list[tuple[str, float]]) -> list[KeyOutline]:
    """Adjacent (label, width) keys, from left to right."""
    outlines = []
    for label, width in keys:
        outlines.append(_outline(label, left, row, width))
        left += width
    return outlines


def _same_width(labels: str, width: float = 1) -> list[tuple[str, float]]:
    """Space-separated labels as keys of one width."""
    return [(label, width) for label in labels.split()]


BACKDROP = Backdrop(
    grid_cols=round(_WIDTH * _UNIT),
    grid_rows=round(_HEIGHT * _UNIT),
    unit=_UNIT,
    keys=[
        # Main block; every row ends at 14.35.
        *_row(0, 0, [('Esc', 0.955), *_same_width(
            'F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 Ins PrtSc Del', _F_KEY)]),
        *_row(1, 0, [('º', 0.9), *_same_width("1 2 3 4 5 6 7 8 9 0 ' ¡"), ('Bksp', 1.45)]),
        *_row(2, 0, [('Tab', 1.3), *_same_width('Q W E R T Y U I O P ` +')]),
        *_row(3, 0, [('Caps', 1.6), *_same_width('A S D F G H J K L Ñ ´ Ç')]),
        *_row(4, 0, [('Shift', 1.15), *_same_width('< Z X C V B N M , . -'), ('Shift', 2.2)]),
        *_row(5, 0, [('Ctrl', 1.15), *_same_width('Fn ❖ Alt'), ('Space', 5),
                     *_same_width('AltGr ⬢')]),
        _outline('Enter', 13.6, 2, 0.75, rows=2),
        # Arrows, half set below the main block.
        _outline('↑', 12.15, 5, _ARROW_KEY),
        *_row(6, 11.05, _same_width('← ↓ →', _ARROW_KEY)),
        # Number pad, with the navigation keys above it.
        *_row(0, _PAD_LEFT, _same_width('Home End PgUp PgDn', _PAD_KEY)),
        *_row(1, _PAD_LEFT, _same_width('Num / * −', _PAD_KEY)),
        *_row(2, _PAD_LEFT, _same_width('7 8 9', _PAD_KEY)),
        *_row(3, _PAD_LEFT, _same_width('4 5 6', _PAD_KEY)),
        *_row(4, _PAD_LEFT, _same_width('1 2 3', _PAD_KEY)),
        *_row(5, _PAD_LEFT, [('0', 2 * _PAD_KEY), ('.', _PAD_KEY)]),
        _outline('+', _PAD_LEFT + 3 * _PAD_KEY, 2, _PAD_KEY, rows=2),
        _outline('Ent', _PAD_LEFT + 3 * _PAD_KEY, 4, _PAD_KEY, rows=2),
    ],
)

# The strips that light these keys in the photos.
_GROUPS = {
    'arrows': ['16', '17', '18'],
    'numpad': ['20', '21', '22', '23'],
}

# Effects that need single keys. On the author's laptop 'type' leaves the
# keyboard black and 'rain' lights only its right side; Lenovo Legion Toolkit
# (LenovoLegionToolkit-Team fork) hides these three on 24-zone keyboards.
_UNSUPPORTED_EFFECTS = frozenset({'rain', 'ripple', 'type'})

# On the author's laptop color-wave runs with four colors and leaves the
# keyboard black with six; five were not tried.
_MAX_COLORS = {'color-wave': 4}

MODEL = KeyboardModel(
    pid='C195',
    display_name='Legion 5 Gen 10 15IRX10',
    keys=_KEYBOARD_KEYS,
    groups=_GROUPS,
    grid_cols=len(_KEYBOARD_KEYS),
    grid_rows=1,
    backdrop=BACKDROP,
    unsupported_effects=_UNSUPPORTED_EFFECTS,
    narrow_color_wave=True,  # 2 or 3 zones, seen on the author's laptop
    max_colors=_MAX_COLORS,
)
