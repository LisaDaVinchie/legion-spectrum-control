"""Platform LEDs and the legion_hwmon fan and temperature sensors in sysfs."""

import glob

SYSFS_LEDS = {
    'ylogo': '/sys/class/leds/platform::ylogo/brightness',
    'ioport': '/sys/class/leds/platform::ioport/brightness',
    'kbd_backlight': '/sys/class/leds/platform::kbd_backlight/brightness',
}
PLATFORM_PROFILE = '/sys/firmware/acpi/platform_profile'
HWMON_GLOB = '/sys/class/hwmon/hwmon*/'
LEGION_HWMON_NAME = 'legion_hwmon'
FANS = (1, 2, 3)
TEMPERATURES = ((1, 'cpu_temp'), (2, 'gpu_temp'))


def read_sysfs(path):
    """Stripped contents of a sysfs file, or None when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().strip()
    except (OSError, ValueError):
        return None


def write_sysfs(path, value):
    """Write a value to a sysfs file; True on success."""
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(str(value))
        return True
    except OSError:
        return False


def find_legion_hwmon():
    """Directory of the legion_hwmon device (with a trailing slash), or None."""
    for directory in sorted(glob.glob(HWMON_GLOB)):
        if read_sysfs(directory + 'name') == LEGION_HWMON_NAME:
            return directory
    return None


def _to_int(text, default):
    """Integer value of a sysfs reading, or default when it is not a number."""
    return int(text) if text and text.isdigit() else default


def read_sensors() -> dict:
    """LED levels and platform profile; fans (rpm) and temperatures (°C) when present."""
    data = {name: _to_int(read_sysfs(path), 0) for name, path in SYSFS_LEDS.items()}
    data['profile'] = read_sysfs(PLATFORM_PROFILE) or ''
    hwmon = find_legion_hwmon()
    if hwmon:
        for i in FANS:
            data[f'fan{i}'] = _to_int(read_sysfs(f'{hwmon}fan{i}_input'), None)
        for i, key in TEMPERATURES:
            millidegrees = _to_int(read_sysfs(f'{hwmon}temp{i}_input'), None)
            data[key] = None if millidegrees is None else round(millidegrees / 1000, 1)
    return data


def write_led(name, value) -> bool:
    """Set a platform LED's brightness; False for an unknown LED or a failed write."""
    path = SYSFS_LEDS.get(name)
    return path is not None and write_sysfs(path, value)
