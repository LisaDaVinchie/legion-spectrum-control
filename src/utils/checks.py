"""Read-only device reports for the CLI: `info` and `status`."""

from utils.protocol_operations import (
    get_brightness,
    get_profile,
    get_logo_status,
    check_compatibility, get_key_count
)

from models.base import ZONE_ALL, ZONE_LOGO


def get_info(dev, model):
    """Print device state and the model's LED counts per zone."""
    print(f"Model:      {model.display_name} (PID {model.pid})")
    print(f"Compatible: {check_compatibility(dev)}")
    rows, cols = get_key_count(dev)
    print(f"Layout:     {cols}x{rows}")
    print(f"Brightness: {get_brightness(dev)}/9")
    print(f"Profile:    {get_profile(dev)}")
    if ZONE_LOGO in model.zones:
        print(f"Logo:       {'on' if get_logo_status(dev) else 'off'}")
    for zone, codes in model.zone_codes.items():
        if zone != ZONE_ALL:
            print(f"{zone.capitalize() + ':':11s} {len(codes)} LEDs")


def status(dev, model):
    """Print brightness, profile and, if the model has one, the logo state."""
    print(f"Brightness: {get_brightness(dev)}/9")
    print(f"Profile:    {get_profile(dev)}")
    if ZONE_LOGO in model.zones:
        print(f"Logo:       {'on' if get_logo_status(dev) else 'off'}")
