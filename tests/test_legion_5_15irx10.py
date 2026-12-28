"""Tests for the 24-zone Legion 5 15IRX10 model and its use by presets and the web UI."""

import pytest

from models.base import ALL_KEY, ZONE_KEYBOARD
from models.legion_5_15irx10 import MODEL
from models.registry import get_model
from utils.backend.model_payload import model_payload

# Confirmed on hardware: 0x0015 lights a zone, 0x0019 does not.
CONFIRMED_CODES = list(range(0x0001, 0x0019))


def test_registered_under_c195():
    assert get_model("c195") is MODEL


def test_has_the_24_confirmed_zone_codes_in_order():
    assert [k.code for k in MODEL.keys] == CONFIRMED_CODES
    assert [k.name for k in MODEL.keys] == [str(i) for i in range(24)]


def test_only_the_keyboard_zone():
    assert MODEL.zones == {ZONE_KEYBOARD}
    assert MODEL.zone_codes == {ZONE_KEYBOARD: CONFIRMED_CODES, "all": [ALL_KEY]}


def test_groups_are_the_strips_that_light_those_keys():
    assert MODEL.groups == {"arrows": ["16", "17", "18"], "numpad": ["20", "21", "22", "23"]}
    assert MODEL.resolve_group("arrows") == [0x0011, 0x0012, 0x0013]
    assert MODEL.resolve_group("numpad") == [0x0015, 0x0016, 0x0017, 0x0018]


def test_tiles_fit_the_grid_without_overlap():
    cells = set()
    for k in MODEL.keys:
        assert 1 <= k.col and k.col + k.col_span - 1 <= MODEL.grid_cols
        assert 1 <= k.row and k.row + k.row_span - 1 <= MODEL.grid_rows
        tile = {(c, r) for c in range(k.col, k.col + k.col_span)
                for r in range(k.row, k.row + k.row_span)}
        assert not cells & tile, k.name
        cells |= tile


def test_zones_are_24_equal_strips_left_to_right():
    assert (MODEL.grid_cols, MODEL.grid_rows) == (24, 1)
    assert [(k.col, k.col_span, k.row, k.row_span) for k in MODEL.keys] == [
        (i + 1, 1, 1, 1) for i in range(24)]


def test_backdrop_outlines_every_physical_key():
    backdrop = MODEL.backdrop
    assert backdrop is not None
    assert len(backdrop.keys) == 102  # ISO: one more than the ANSI layout
    for k in backdrop.keys:
        assert k.col + k.col_span - 1 <= backdrop.grid_cols
        assert k.row + k.row_span - 1 <= backdrop.grid_rows


def test_backdrop_keys_do_not_overlap():
    keys = MODEL.backdrop.keys
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            apart = (a.col + a.col_span <= b.col or b.col + b.col_span <= a.col
                     or a.row + a.row_span <= b.row or b.row + b.row_span <= a.row)
            assert apart, (a, b)


# A key seen lit in the photo of each zone.
@pytest.mark.parametrize("zone, label", list(enumerate([
    "Ctrl", "Fn", "Fn", "Z", "Alt", "X", "C", "V", "V", "B", "N", "N", "M", "AltGr", "⬢", "-",
    "←", "↑", "→", "Shift", "0", ".", ".", "Ent"])))
def test_every_zone_crosses_the_key_it_lights(zone, label):
    backdrop = MODEL.backdrop
    left, right = (backdrop.grid_cols * edge / 24 for edge in (zone, zone + 1))
    assert any(k.col - 1 < right and k.col - 1 + k.col_span > left
               for k in backdrop.keys if k.label == label)


def test_web_payload_has_no_perimeter_or_logo_and_a_backdrop():
    payload = model_payload(MODEL)
    assert payload["zones"] == [ZONE_KEYBOARD]
    assert len(payload["keys"]) == 24
    assert payload["unsupported_effects"] == ["rain", "ripple", "type"]
    assert payload["narrow_color_wave"] is True
    esc = payload["backdrop"]["keys"][0]
    assert payload["backdrop"]["unit"] == 100
    assert esc == {"label": "Esc", "col": 1, "col_span": 96, "row": 1, "row_span": 70}
