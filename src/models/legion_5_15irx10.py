"""
Legion 5 Gen 10 15IRX10 — 24-zone RGB keyboard. USB product ID C195.

The keyboard has no per-key lighting: 24 zones, each addressed by one
keycode, 0x0001-0x0018 in order (zone n has code n + 1). Confirmed on the
author's laptop (0x0015 lights a zone, 0x0019 does not), and the same
numbering as Lenovo Legion Toolkit (SpectrumKeyboard24ZoneControl.xaml) and
legion-control-linux (048d:c195, LED ids 1..24).

LAYOUT: the zones are 24 equal-width, full-height vertical strips across
the whole keyboard, numbered left to right. All three tools that draw
24-zone Legion keyboards agree on this (Lenovo Legion Toolkit, legion-
control-linux and LOQ-24-zone-RGB-controller), so the zone grid is 24 x 1.

The web UI draws the physical keys faintly under the strips (BACKDROP), so
each strip shows which keys it covers. The key outlines are the Legion Pro 7
16IAX10H's: the LOQ 24-zone controller's keyboard picture has that same
full-size layout (F-row with Ins/PrtSc/Del and Home/End/PgUp/PgDn, numpad,
lowered arrow cluster). A key belongs to the strip its centre falls in; the
key groups below are derived with the same rule, so `keys arrows:red` lights
the strips the UI shows under the arrow keys.

There is no perimeter strip and no lid logo, so the model has only the
'keyboard' zone and the CLI and web UI hide perimeter and logo controls.
"""

from .base import Backdrop, Key, KeyboardModel, KeyOutline, ZONE_KEYBOARD
from .legion_pro7_16iax10h import MODEL as _PRO7

ZONE_CODES = list(range(0x0001, 0x0019))

_KEYBOARD_KEYS = [
    Key(str(index), code, ZONE_KEYBOARD, col=index + 1, col_span=1, row=1, row_span=1)
    for index, code in enumerate(ZONE_CODES)
]

BACKDROP = Backdrop(
    grid_cols=_PRO7.grid_cols,
    grid_rows=_PRO7.grid_rows,
    keys=[KeyOutline(k.display_label, k.col, k.col_span, k.row, k.row_span)
          for k in _PRO7.grid_keys()],
)


def _zone_under(key: Key) -> str:
    """Name of the strip that holds the centre of a Pro 7 layout key."""
    centre = (key.col - 1 + key.col_span / 2) / BACKDROP.grid_cols
    return str(min(int(centre * len(ZONE_CODES)), len(ZONE_CODES) - 1))


def _zones_under(group: str) -> list[str]:
    """Strips under the keys of one of the Pro 7 layout's key groups, left to right."""
    zones = {_zone_under(_PRO7.by_name[name]) for name in _PRO7.groups[group]}
    return sorted(zones, key=int)


_GROUPS = {group: _zones_under(group) for group in ('arrows', 'numpad')}

MODEL = KeyboardModel(
    pid='C195',
    display_name='Legion 5 Gen 10 15IRX10',
    keys=_KEYBOARD_KEYS,
    groups=_GROUPS,
    grid_cols=len(_KEYBOARD_KEYS),
    grid_rows=1,
    backdrop=BACKDROP,
)
