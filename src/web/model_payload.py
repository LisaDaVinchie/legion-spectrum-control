"""The keyboard model as JSON for the web UI (served at GET /model).

The page draws its grid, perimeter strips and zone controls from this
payload instead of keeping its own copy of any laptop's layout.
"""

from models.base import ZONE_ALL, KeyboardModel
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
    }
