"""
Legion 5 Gen 10 15IRX10 — 24-zone RGB keyboard. USB product ID C195.

The keyboard has no per-key lighting: 24 zones, each addressed by one
keycode, 0x0001-0x0014 then 0x0016-0x0019 (0x0015 is skipped). The codes
are confirmed on hardware. Zones are named '0'..'23' in keycode order.

LAYOUT (web UI grid, 74 sub-columns x 6 rows), as vertical slices from left
to right:
  - zones 0-16: the main key block, one full-height column each;
  - zones 17-19: the arrow keys, side by side in the bottom row;
  - zone 20: a full-height column between the arrows and the numpad;
  - zones 21-23: the numpad, one full-height column each.
Only the arrow and numpad zones are known for certain; the order of the
other slices is the best current description. Correct a zone's col/row
here if it lights a different region; the web UI follows this file.

There is no perimeter strip and no lid logo, so the model has only the
'keyboard' zone and the CLI and web UI hide perimeter and logo controls.
"""

from .base import Key, KeyboardModel, ZONE_KEYBOARD

_ROWS = 6        # grid rows: the visual height of the keyboard
_SLICE = 3       # sub-columns per zone tile

_MAIN_CODES = list(range(0x0001, 0x0012))         # zones 0-16
_ARROW_CODES = [0x0012, 0x0013, 0x0014]           # zones 17-19
_GAP_CODE = 0x0016                                # zone 20
_NUMPAD_CODES = [0x0017, 0x0018, 0x0019]          # zones 21-23


def _zone(index: int, code: int, col: int, row: int = 1, row_span: int = _ROWS) -> Key:
    return Key(str(index), code, ZONE_KEYBOARD,
               col=col, col_span=_SLICE, row=row, row_span=row_span)


def _build_keys() -> list[Key]:
    keys = []
    col = 1
    for code in _MAIN_CODES:
        keys.append(_zone(len(keys), code, col))
        col += _SLICE
    col += 1  # gap after the main block
    for code in _ARROW_CODES:
        keys.append(_zone(len(keys), code, col, row=_ROWS, row_span=1))
        col += _SLICE
    col += 1  # gap after the arrows
    for code in [_GAP_CODE] + _NUMPAD_CODES:
        keys.append(_zone(len(keys), code, col))
        col += _SLICE
    return keys


_KEYBOARD_KEYS = _build_keys()

_GROUPS = {
    'arrows': ['17', '18', '19'],
    'numpad': ['21', '22', '23'],
}

MODEL = KeyboardModel(
    pid='C195',
    display_name='Legion 5 Gen 10 15IRX10',
    keys=_KEYBOARD_KEYS,
    groups=_GROUPS,
    grid_cols=_KEYBOARD_KEYS[-1].col + _SLICE - 1,
    grid_rows=_ROWS,
)
