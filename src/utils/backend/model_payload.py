"""The keyboard model as JSON for the web UI (served at GET /model).

The page draws its grid, perimeter strips and zone controls from this
payload instead of keeping its own copy of any laptop's layout.
"""

from dataclasses import asdict

from models.base import ZONE_ALL, Backdrop, KeyboardModel
from models.registry import get_model_for_detected_pid
from utils.hid_helpers import detect_spectrum_device


def detected_model() -> KeyboardModel:
    """Model of the attached device, honouring LEGION_MODEL_PID.

    Raises models.registry.UnknownModelError when neither gives a model.
    """
    device = detect_spectrum_device()
    return get_model_for_detected_pid(device.pid if device else None)


def model_payload(model: KeyboardModel) -> dict:
    """JSON-ready description of a model's LEDs, zones and groups."""
    return {
        'pid': model.pid,
        'display_name': model.display_name,
        'grid_cols': model.grid_cols,
        'grid_rows': model.grid_rows,
        'zones': [zone for zone in model.zone_codes if zone != ZONE_ALL],
        'groups': dict(model.groups),
        'unsupported_effects': sorted(model.unsupported_effects),
        'narrow_color_wave': model.narrow_color_wave,
        'keys': [
            {
                'name': k.name,
                'label': k.display_label,
                'code': k.code,
                'zone': k.zone,
                'col': k.col,
                'col_span': k.col_span,
                'row': k.row,
                'row_span': k.row_span,
            }
            for k in model.keys
        ],
        'backdrop': _backdrop_payload(model.backdrop),
    }


def _backdrop_payload(backdrop: Backdrop | None) -> dict | None:
    """Key outlines drawn under a zoned keyboard's tiles, or None."""
    if backdrop is None:
        return None
    return {
        'grid_cols': backdrop.grid_cols,
        'grid_rows': backdrop.grid_rows,
        'unit': backdrop.unit,
        'keys': [asdict(k) for k in backdrop.keys],
    }
