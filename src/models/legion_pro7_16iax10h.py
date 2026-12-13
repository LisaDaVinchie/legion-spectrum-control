"""
Legion Pro 7 16IAX10H (83F5) — the laptop this project was originally built
and tested on. USB product ID C197.

RECONCILIATION NOTE:
The original spectrum-ctl.py had two tables that disagreed with each other:
KEY_NAMES (CLI) and KB_KEYS (web UI visualizer). KEY_NAMES contained a
confirmed bug — 'lshift' and 'lctrl' were both mapped to 0x01f5, which is
actually PERIM_FRONT[0] (a perimeter accent LED, not a keyboard key). From
there, KEY_NAMES' bottom-left cluster (fn/win/lalt) and its Z-M row were
shifted by one key relative to KB_KEYS — matching a comment already in
spectrum-web.py: "keycodes shifted 1 position right vs KEY_NAMES".

KB_KEYS is the array that was actually rendered and used against real
hardware (it drives the working per-key visualizer), so it was treated as
the source of truth below. KEY_NAMES was discarded where the two conflicted.

UNCERTAIN — please confirm on real hardware if you get the chance:
  - 'win'   (0x0096, diamond/❖ glyph in the original UI) — guessed name,
            positioned where a Windows/Legion key would sit.
  - 'rctrl' (0x009b, hexagon/⬒ glyph in the original UI) — guessed name,
            positioned where a right-Ctrl or context-menu key would sit.
"""

from .base import Key, KeyboardModel, ZONE_KEYBOARD, ZONE_LOGO, ZONE_PERIMETER

_KEYBOARD_KEYS = [
    # --- Row 1: function row ---
    Key('esc',       0x0001, ZONE_KEYBOARD, col=1,  col_span=4, row=1, row_span=1, label='Esc'),
    Key('f1',        0x0002, ZONE_KEYBOARD, col=6,  col_span=3, row=1, row_span=1, label='F1'),
    Key('f2',        0x0003, ZONE_KEYBOARD, col=9,  col_span=4, row=1, row_span=1, label='F2'),
    Key('f3',        0x0004, ZONE_KEYBOARD, col=13, col_span=3, row=1, row_span=1, label='F3'),
    Key('f4',        0x0005, ZONE_KEYBOARD, col=16, col_span=4, row=1, row_span=1, label='F4'),
    Key('f5',        0x0006, ZONE_KEYBOARD, col=21, col_span=3, row=1, row_span=1, label='F5'),
    Key('f6',        0x0007, ZONE_KEYBOARD, col=24, col_span=4, row=1, row_span=1, label='F6'),
    Key('f7',        0x0008, ZONE_KEYBOARD, col=28, col_span=3, row=1, row_span=1, label='F7'),
    Key('f8',        0x0009, ZONE_KEYBOARD, col=31, col_span=4, row=1, row_span=1, label='F8'),
    Key('f9',        0x000a, ZONE_KEYBOARD, col=36, col_span=3, row=1, row_span=1, label='F9'),
    Key('f10',       0x000b, ZONE_KEYBOARD, col=39, col_span=4, row=1, row_span=1, label='F10'),
    Key('f11',       0x000c, ZONE_KEYBOARD, col=43, col_span=3, row=1, row_span=1, label='F11'),
    Key('f12',       0x000d, ZONE_KEYBOARD, col=46, col_span=4, row=1, row_span=1, label='F12'),
    Key('insert',    0x000e, ZONE_KEYBOARD, col=51, col_span=3, row=1, row_span=1, label='Ins'),
    Key('prtsc',     0x000f, ZONE_KEYBOARD, col=54, col_span=3, row=1, row_span=1, label='PrtSc'),
    Key('delete',    0x0010, ZONE_KEYBOARD, col=57, col_span=4, row=1, row_span=1, label='Del'),
    Key('home',      0x0011, ZONE_KEYBOARD, col=62, col_span=3, row=1, row_span=1, label='Home'),
    Key('end',       0x0012, ZONE_KEYBOARD, col=65, col_span=3, row=1, row_span=1, label='End'),
    Key('pgup',      0x0013, ZONE_KEYBOARD, col=68, col_span=3, row=1, row_span=1, label='PgUp'),
    Key('pgdn',      0x0014, ZONE_KEYBOARD, col=71, col_span=3, row=1, row_span=1, label='PgDn'),

    # --- Row 2: number row ---
    Key('tilde',     0x0016, ZONE_KEYBOARD, col=1,  col_span=4, row=2, row_span=1, label='~'),
    Key('1',         0x0017, ZONE_KEYBOARD, col=5,  col_span=4, row=2, row_span=1),
    Key('2',         0x0018, ZONE_KEYBOARD, col=9,  col_span=4, row=2, row_span=1),
    Key('3',         0x0019, ZONE_KEYBOARD, col=13, col_span=4, row=2, row_span=1),
    Key('4',         0x001a, ZONE_KEYBOARD, col=17, col_span=4, row=2, row_span=1),
    Key('5',         0x001b, ZONE_KEYBOARD, col=21, col_span=4, row=2, row_span=1),
    Key('6',         0x001c, ZONE_KEYBOARD, col=25, col_span=4, row=2, row_span=1),
    Key('7',         0x001d, ZONE_KEYBOARD, col=29, col_span=4, row=2, row_span=1),
    Key('8',         0x001e, ZONE_KEYBOARD, col=33, col_span=4, row=2, row_span=1),
    Key('9',         0x001f, ZONE_KEYBOARD, col=37, col_span=4, row=2, row_span=1),
    Key('0',         0x0020, ZONE_KEYBOARD, col=41, col_span=4, row=2, row_span=1),
    Key('minus',     0x0021, ZONE_KEYBOARD, col=45, col_span=4, row=2, row_span=1, label='-'),
    Key('equals',    0x0022, ZONE_KEYBOARD, col=49, col_span=4, row=2, row_span=1, label='='),
    Key('backspace', 0x0038, ZONE_KEYBOARD, col=53, col_span=8, row=2, row_span=1, label='Bksp'),
    Key('numlock',   0x0026, ZONE_KEYBOARD, col=62, col_span=3, row=2, row_span=1, label='Num'),
    Key('numdiv',    0x0027, ZONE_KEYBOARD, col=65, col_span=3, row=2, row_span=1, label='/'),
    Key('nummul',    0x0028, ZONE_KEYBOARD, col=68, col_span=3, row=2, row_span=1, label='*'),
    Key('numsub',    0x0029, ZONE_KEYBOARD, col=71, col_span=3, row=2, row_span=1, label='−'),

    # --- Row 3: QWERTY row ---
    Key('tab',       0x0040, ZONE_KEYBOARD, col=1,  col_span=6, row=3, row_span=1, label='Tab'),
    Key('q',         0x0042, ZONE_KEYBOARD, col=7,  col_span=4, row=3, row_span=1, label='Q'),
    Key('w',         0x0043, ZONE_KEYBOARD, col=11, col_span=4, row=3, row_span=1, label='W'),
    Key('e',         0x0044, ZONE_KEYBOARD, col=15, col_span=4, row=3, row_span=1, label='E'),
    Key('r',         0x0045, ZONE_KEYBOARD, col=19, col_span=4, row=3, row_span=1, label='R'),
    Key('t',         0x0046, ZONE_KEYBOARD, col=23, col_span=4, row=3, row_span=1, label='T'),
    Key('y',         0x0047, ZONE_KEYBOARD, col=27, col_span=4, row=3, row_span=1, label='Y'),
    Key('u',         0x0048, ZONE_KEYBOARD, col=31, col_span=4, row=3, row_span=1, label='U'),
    Key('i',         0x0049, ZONE_KEYBOARD, col=35, col_span=4, row=3, row_span=1, label='I'),
    Key('o',         0x004a, ZONE_KEYBOARD, col=39, col_span=4, row=3, row_span=1, label='O'),
    Key('p',         0x004b, ZONE_KEYBOARD, col=43, col_span=4, row=3, row_span=1, label='P'),
    Key('lbracket',  0x004c, ZONE_KEYBOARD, col=47, col_span=4, row=3, row_span=1, label='['),
    Key('rbracket',  0x004d, ZONE_KEYBOARD, col=51, col_span=4, row=3, row_span=1, label=']'),
    Key('backslash', 0x004e, ZONE_KEYBOARD, col=55, col_span=6, row=3, row_span=1, label='\\'),
    Key('num7',      0x004f, ZONE_KEYBOARD, col=62, col_span=3, row=3, row_span=1, label='7'),
    Key('num8',      0x0050, ZONE_KEYBOARD, col=65, col_span=3, row=3, row_span=1, label='8'),
    Key('num9',      0x0051, ZONE_KEYBOARD, col=68, col_span=3, row=3, row_span=1, label='9'),
    Key('numadd',    0x0068, ZONE_KEYBOARD, col=71, col_span=3, row=3, row_span=2, label='+'),

    # --- Row 4: home row ---
    Key('caps',      0x0055, ZONE_KEYBOARD, col=1,  col_span=7, row=4, row_span=1, label='Caps'),
    Key('a',         0x006d, ZONE_KEYBOARD, col=8,  col_span=4, row=4, row_span=1, label='A'),
    Key('s',         0x006e, ZONE_KEYBOARD, col=12, col_span=4, row=4, row_span=1, label='S'),
    Key('d',         0x0058, ZONE_KEYBOARD, col=16, col_span=4, row=4, row_span=1, label='D'),
    Key('f',         0x0059, ZONE_KEYBOARD, col=20, col_span=4, row=4, row_span=1, label='F'),
    Key('g',         0x005a, ZONE_KEYBOARD, col=24, col_span=4, row=4, row_span=1, label='G'),
    Key('h',         0x0071, ZONE_KEYBOARD, col=28, col_span=4, row=4, row_span=1, label='H'),
    Key('j',         0x0072, ZONE_KEYBOARD, col=32, col_span=4, row=4, row_span=1, label='J'),
    Key('k',         0x005b, ZONE_KEYBOARD, col=36, col_span=4, row=4, row_span=1, label='K'),
    Key('l',         0x005c, ZONE_KEYBOARD, col=40, col_span=4, row=4, row_span=1, label='L'),
    Key('semicolon', 0x005d, ZONE_KEYBOARD, col=44, col_span=4, row=4, row_span=1, label=';'),
    Key('quote',     0x005f, ZONE_KEYBOARD, col=48, col_span=4, row=4, row_span=1, label="'"),
    Key('enter',     0x0077, ZONE_KEYBOARD, col=52, col_span=9, row=4, row_span=1, label='Enter'),
    Key('num4',      0x0079, ZONE_KEYBOARD, col=62, col_span=3, row=4, row_span=1, label='4'),
    Key('num5',      0x007b, ZONE_KEYBOARD, col=65, col_span=3, row=4, row_span=1, label='5'),
    Key('num6',      0x007c, ZONE_KEYBOARD, col=68, col_span=3, row=4, row_span=1, label='6'),

    # --- Row 5: shift row ---
    Key('lshift',    0x006a, ZONE_KEYBOARD, col=1,  col_span=9,  row=5, row_span=1, label='Shift'),
    Key('z',         0x0082, ZONE_KEYBOARD, col=10, col_span=4,  row=5, row_span=1, label='Z'),
    Key('x',         0x0083, ZONE_KEYBOARD, col=14, col_span=4,  row=5, row_span=1, label='X'),
    Key('c',         0x006f, ZONE_KEYBOARD, col=18, col_span=4,  row=5, row_span=1, label='C'),
    Key('v',         0x0070, ZONE_KEYBOARD, col=22, col_span=4,  row=5, row_span=1, label='V'),
    Key('b',         0x0087, ZONE_KEYBOARD, col=26, col_span=4,  row=5, row_span=1, label='B'),
    Key('n',         0x0088, ZONE_KEYBOARD, col=30, col_span=4,  row=5, row_span=1, label='N'),
    Key('m',         0x0073, ZONE_KEYBOARD, col=34, col_span=4,  row=5, row_span=1, label='M'),
    Key('comma',     0x0074, ZONE_KEYBOARD, col=38, col_span=4,  row=5, row_span=1, label=','),
    Key('period',    0x0075, ZONE_KEYBOARD, col=42, col_span=4,  row=5, row_span=1, label='.'),
    Key('slash',     0x0076, ZONE_KEYBOARD, col=46, col_span=4,  row=5, row_span=1, label='/'),
    Key('rshift',    0x008d, ZONE_KEYBOARD, col=50, col_span=11, row=5, row_span=1, label='Shift'),
    Key('num1',      0x008e, ZONE_KEYBOARD, col=62, col_span=3,  row=5, row_span=1, label='1'),
    Key('num2',      0x0090, ZONE_KEYBOARD, col=65, col_span=3,  row=5, row_span=1, label='2'),
    Key('num3',      0x0092, ZONE_KEYBOARD, col=68, col_span=3,  row=5, row_span=1, label='3'),
    Key('numenter',  0x00a7, ZONE_KEYBOARD, col=71, col_span=3,  row=5, row_span=2, label='Ent'),

    # --- Row 6: bottom row ---
    Key('lctrl',     0x007f, ZONE_KEYBOARD, col=1,  col_span=6,  row=6, row_span=1, label='Ctrl'),
    Key('fn',        0x0080, ZONE_KEYBOARD, col=7,  col_span=4,  row=6, row_span=1, label='Fn'),
    # UNCERTAIN, see module docstring
    Key('win',       0x0096, ZONE_KEYBOARD, col=11, col_span=5,  row=6, row_span=1, label='❖'),
    Key('lalt',      0x0097, ZONE_KEYBOARD, col=16, col_span=5,  row=6, row_span=1, label='Alt'),
    Key('space',     0x0098, ZONE_KEYBOARD, col=21, col_span=22, row=6, row_span=1, label=''),
    Key('ralt',      0x009a, ZONE_KEYBOARD, col=43, col_span=5,  row=6, row_span=1, label='Alt'),
    # UNCERTAIN, see module docstring
    Key('rctrl',     0x009b, ZONE_KEYBOARD, col=48, col_span=5,  row=6, row_span=1, label='⬢'),
    Key('up',        0x009d, ZONE_KEYBOARD, col=55, col_span=3,  row=6, row_span=1, label='↑'),
    Key('num0',      0x00a3, ZONE_KEYBOARD, col=62, col_span=6,  row=6, row_span=1, label='0'),
    Key('numdot',    0x00a5, ZONE_KEYBOARD, col=68, col_span=3,  row=6, row_span=1, label='.'),

    # --- Row 7: arrow cluster ---
    Key('left',      0x009c, ZONE_KEYBOARD, col=52, col_span=3, row=7, row_span=1, label='←'),
    Key('down',      0x009f, ZONE_KEYBOARD, col=55, col_span=3, row=7, row_span=1, label='↓'),
    Key('right',     0x00a1, ZONE_KEYBOARD, col=58, col_span=3, row=7, row_span=1, label='→'),
]

# Perimeter accent LEDs. Ordering preserved from the original PERIMETER_KEYS
# list: rear strip (18 LEDs, left-to-right across the back), then side+front
# strip (10 LEDs). Split into named sub-groups matching the web UI's visual
# layout (PERIM_REAR_TOP / PERIM_REAR_BOT / PERIM_FRONT).
_PERIMETER_KEYS = [
    # Rear strip, top half (left-to-right)
    Key('perim_rear_top_1',  0x03e9, ZONE_PERIMETER, label='1'),
    Key('perim_rear_top_2',  0x03ea, ZONE_PERIMETER, label='2'),
    Key('perim_rear_top_3',  0x03eb, ZONE_PERIMETER, label='3'),
    Key('perim_rear_top_4',  0x03ec, ZONE_PERIMETER, label='4'),
    Key('perim_rear_top_5',  0x03ed, ZONE_PERIMETER, label='5'),
    Key('perim_rear_top_6',  0x03ee, ZONE_PERIMETER, label='6'),
    Key('perim_rear_top_7',  0x03ef, ZONE_PERIMETER, label='7'),
    Key('perim_rear_top_8',  0x03f0, ZONE_PERIMETER, label='8'),
    Key('perim_rear_top_9',  0x03f1, ZONE_PERIMETER, label='9'),
    Key('perim_rear_top_10', 0x03f2, ZONE_PERIMETER, label='10'),
    # Rear strip, bottom half (note: physically reversed order, right-to-left,
    # matching PERIM_REAR_BOT in the original web UI)
    Key('perim_rear_bot_1',  0x03fa, ZONE_PERIMETER, label='11'),
    Key('perim_rear_bot_2',  0x03f9, ZONE_PERIMETER, label='12'),
    Key('perim_rear_bot_3',  0x03f8, ZONE_PERIMETER, label='13'),
    Key('perim_rear_bot_4',  0x03f7, ZONE_PERIMETER, label='14'),
    Key('perim_rear_bot_5',  0x03f6, ZONE_PERIMETER, label='15'),
    Key('perim_rear_bot_6',  0x03f5, ZONE_PERIMETER, label='16'),
    Key('perim_rear_bot_7',  0x03f4, ZONE_PERIMETER, label='17'),
    Key('perim_rear_bot_8',  0x03f3, ZONE_PERIMETER, label='18'),
    # Side + front strip (left-to-right)
    Key('perim_front_1',  0x01f5, ZONE_PERIMETER, label='F1'),
    Key('perim_front_2',  0x01f6, ZONE_PERIMETER, label='F2'),
    Key('perim_front_3',  0x01f7, ZONE_PERIMETER, label='F3'),
    Key('perim_front_4',  0x01f8, ZONE_PERIMETER, label='F4'),
    Key('perim_front_5',  0x01f9, ZONE_PERIMETER, label='F5'),
    Key('perim_front_6',  0x01fa, ZONE_PERIMETER, label='F6'),
    Key('perim_front_7',  0x01fb, ZONE_PERIMETER, label='F7'),
    Key('perim_front_8',  0x01fc, ZONE_PERIMETER, label='F8'),
    Key('perim_front_9',  0x01fd, ZONE_PERIMETER, label='F9'),
    Key('perim_front_10', 0x01fe, ZONE_PERIMETER, label='F10'),
]

_LOGO_KEY = [
    # The lid "LEGION" text LED. This zone name is specific to this model —
    # it is not a universal zone every laptop has. The 15IRX10, for
    # instance, has a power-button LED here instead ('power_button'), not
    # a lid logo.
    Key('logo', 0x05DD, ZONE_LOGO),
]

_GROUPS = {
    'wasd':   ['w', 'a', 's', 'd'],
    'arrows': ['up', 'down', 'left', 'right'],
    'numpad': [
        'numlock', 'numdiv', 'nummul', 'numsub',
        'num7', 'num8', 'num9', 'numadd',
        'num4', 'num5', 'num6',
        'num1', 'num2', 'num3', 'numenter',
        'num0', 'numdot',
    ],
    'fkeys': ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8', 'f9', 'f10', 'f11', 'f12'],
}

MODEL = KeyboardModel(
    pid='C197',
    display_name='Legion Pro 7 16IAX10H',
    keys=_KEYBOARD_KEYS + _PERIMETER_KEYS + _LOGO_KEY,
    groups=_GROUPS,
    grid_cols=74,
    grid_rows=7,
)
