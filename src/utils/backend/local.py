"""SpectrumBackend that drives the hardware from this process (needs root)."""

import subprocess
import sys
from pathlib import Path

from utils.backend import hid_preview
from utils.backend.base import RGB, EffectGroup, SpectrumBackend
from utils.backend.model_payload import detected_model, model_payload
from utils.backend.sysfs import read_sensors, write_led

SRC_DIR = Path(__file__).resolve().parents[2]
CLI_MODULE = 'cli.spectrum_ctl'
COMMAND_TIMEOUT_S = 10
DEVICE_BANNER = 'Using device:'


class LocalBackend(SpectrumBackend):
    """Reads sysfs and writes hidraw directly; needs root for the writes."""

    def model(self) -> dict:
        return model_payload(detected_model())

    def sensors(self) -> dict:
        return read_sensors()

    def set_led(self, name: str, value: int) -> bool:
        return write_led(name, value)

    def send_static_keys(self, key_colors: dict[int, RGB]) -> bool:
        return hid_preview.send_static_keys(key_colors)

    def send_effect_groups(self, groups: list[EffectGroup]) -> bool:
        return hid_preview.send_effect_groups(groups)

    def run_command(self, args: list[str]) -> tuple[bool, str]:
        """Run spectrum-ctl in a subprocess, dropping its "Using device:" banner.

        Raises subprocess.TimeoutExpired or OSError when it cannot finish.
        """
        result = subprocess.run(
            [sys.executable, '-m', CLI_MODULE, *args],
            capture_output=True, text=True, timeout=COMMAND_TIMEOUT_S,
            cwd=SRC_DIR, check=False,
        )
        output = (result.stdout + result.stderr).strip()
        lines = [line for line in output.split('\n') if not line.startswith(DEVICE_BANNER)]
        return result.returncode == 0, '\n'.join(lines)
