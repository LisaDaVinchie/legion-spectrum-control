"""
Core data model for per-laptop keyboard/lighting layouts.

Each supported laptop model gets one module (e.g. legion_pro7_16iax10h.py)
that builds a single `KeyboardModel` instance called MODEL. That instance
is the *only* hand-maintained source of truth for that laptop: zone lists,
name->code lookups, key groups, and the web UI's grid layout are all
derived from it rather than kept as separate parallel tables.
"""

from dataclasses import dataclass, field
from functools import cached_property

# Shared conventions, not a closed set. Every model has a physical key
# matrix and (so far) some kind of accent strip, so these two names are
# reused across models for consistency. Beyond that, a model is free to
# define whatever zone names its hardware actually has — e.g. 'logo' for
# a lid-logo LED, 'power_button' for a lit power button, or something
# else entirely for hardware we haven't seen yet. Nothing in this module
# enumerates the full set up front; a KeyboardModel reports its own zones
# via the `zones` property below.
ZONE_KEYBOARD = 'keyboard'
ZONE_PERIMETER = 'perimeter'
ZONE_LOGO = 'logo'

# Pseudo-zone and keycode the Spectrum protocol uses for "every LED".
ZONE_ALL = 'all'
ALL_KEY = 0x0065


# A plain data record: each field is one fact about the LED, so splitting it
# would only scatter them.
@dataclass(frozen=True)
class Key:  # pylint: disable=too-many-instance-attributes
    """A single addressable LED: a main key, a perimeter LED, or any other
    model-specific single-LED zone (lid logo, power button, etc.)."""
    name: str            # short identifier, e.g. 'esc', 'w', 'perim_rear_top_1'
    code: int            # keycode sent to the device, e.g. 0x0001
    zone: str            # e.g. 'keyboard', 'perimeter', 'logo', 'power_button'

    # Grid position for the web UI visualizer. Only meaningful for
    # ZONE_KEYBOARD keys that sit on the CSS grid; every other zone
    # leaves these as None.
    col: int | None = None
    col_span: int | None = None
    row: int | None = None
    row_span: int | None = None

    # Text shown on the web UI tile; defaults to the name.
    label: str | None = None

    @property
    def display_label(self) -> str:
        """The web UI tile text: the label if set, otherwise the name."""
        return self.label if self.label is not None else self.name

    def __post_init__(self):
        if self.zone == ZONE_KEYBOARD and self.col is None:
            raise ValueError(
                f"Key {self.name!r} (0x{self.code:04x}) is in the "
                f"'{ZONE_KEYBOARD}' zone but has no grid position (col/row). "
                f"Every keyboard-zone key must be placeable on the "
                f"visualizer grid."
            )
        if self.zone != ZONE_KEYBOARD and self.col is not None:
            raise ValueError(
                f"Key {self.name!r} (0x{self.code:04x}) is in zone "
                f"'{self.zone}' but has a grid position set. Only "
                f"'{ZONE_KEYBOARD}' zone keys render on the grid."
            )


@dataclass(frozen=True)
class KeyOutline:
    """A physical key drawn for orientation only; it is not an LED."""
    label: str
    col: int
    col_span: int
    row: int
    row_span: int


@dataclass(frozen=True)
class Backdrop:
    """Physical key layout drawn faintly under a zoned keyboard's tiles.

    Zone-lit keyboards (e.g. 24-zone) have far fewer LEDs than keys. The web
    UI stretches the model's zone grid over this outline, so each zone shows
    which keys it covers. The grid is only a coordinate system, as fine as
    the layout needs: unit is how many of its cells make one key pitch.
    """
    grid_cols: int
    grid_rows: int
    unit: int
    keys: list[KeyOutline]


# Also a plain data record: every field is one fact about the laptop.
@dataclass(frozen=True)
class KeyboardModel:  # pylint: disable=too-many-instance-attributes
    """Everything needed to talk to and visualize one laptop's lighting hardware."""
    pid: str                        # USB product ID, e.g. 'C195'
    display_name: str               # e.g. 'Legion 5 15IRX10'
    keys: list[Key]
    groups: dict[str, list[str]] = field(default_factory=dict)  # 'wasd' -> ['w','a','s','d']
    grid_cols: int = 0
    grid_rows: int = 0
    backdrop: Backdrop | None = None   # key outlines under zone tiles, if zoned
    unsupported_effects: frozenset[str] = frozenset()  # effect names the firmware cannot run
    narrow_color_wave: bool = False    # color-wave lights a few LEDs at a time, the rest stay dark
    max_colors: dict[str, int] = field(default_factory=dict)  # effect name -> most colors it takes

    def __post_init__(self):
        names = [k.name for k in self.keys]
        codes = [k.code for k in self.keys]

        dup_names = {n for n in names if names.count(n) > 1}
        if dup_names:
            raise ValueError(f"{self.display_name}: duplicate key name(s): {sorted(dup_names)}")

        dup_codes = {c for c in codes if codes.count(c) > 1}
        if dup_codes:
            dup_str = ', '.join(f'0x{c:04x}' for c in sorted(dup_codes))
            raise ValueError(f"{self.display_name}: duplicate keycode(s): {dup_str}")

        for group_name, member_names in self.groups.items():
            unknown = [n for n in member_names if n not in names]
            if unknown:
                raise ValueError(
                    f"{self.display_name}: group {group_name!r} references "
                    f"unknown key name(s): {unknown}"
                )

    # -- derived indices, built once and cached -----------------------------

    @cached_property
    def by_name(self) -> dict[str, Key]:
        return {k.name: k for k in self.keys}

    @cached_property
    def by_code(self) -> dict[int, Key]:
        return {k.code: k for k in self.keys}

    @cached_property
    def zones(self) -> set[str]:
        """Which zone names this specific model actually has. Use this
        instead of assuming any zone (even 'logo') exists universally."""
        return {k.zone for k in self.keys}

    @cached_property
    def zone_codes(self) -> dict[str, list[int]]:
        """Zone name -> keycodes, in key order, plus the 'all' pseudo-zone."""
        codes: dict[str, list[int]] = {}
        for k in self.keys:
            codes.setdefault(k.zone, []).append(k.code)
        codes[ZONE_ALL] = [ALL_KEY]
        return codes

    # -- convenience accessors ------------------------------------------------

    def keys_in_zone(self, zone: str) -> list[int]:
        return [k.code for k in self.keys if k.zone == zone]

    def resolve_group(self, group_name: str) -> list[int]:
        return [self.by_name[n].code for n in self.groups[group_name]]

    def grid_keys(self) -> list[Key]:
        """Keys with a grid position, for the web UI visualizer."""
        return [k for k in self.keys if k.col is not None]
