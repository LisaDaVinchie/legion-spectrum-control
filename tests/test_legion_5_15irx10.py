"""Tests for the 24-zone Legion 5 15IRX10 model and its use by presets and the web UI."""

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


def test_groups_are_the_strips_under_those_keys():
    assert MODEL.groups == {"arrows": ["17", "18"], "numpad": ["20", "21", "22", "23"]}
    assert MODEL.resolve_group("arrows") == [0x0012, 0x0013]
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
    assert len(backdrop.keys) == 101
    for k in backdrop.keys:
        assert k.col + k.col_span - 1 <= backdrop.grid_cols
        assert k.row + k.row_span - 1 <= backdrop.grid_rows


def test_web_payload_has_no_perimeter_or_logo_and_a_backdrop():
    payload = model_payload(MODEL)
    assert payload["zones"] == [ZONE_KEYBOARD]
    assert len(payload["keys"]) == 24
    esc = payload["backdrop"]["keys"][0]
    assert esc == {"label": "Esc", "col": 1, "col_span": 4, "row": 1, "row_span": 1}
