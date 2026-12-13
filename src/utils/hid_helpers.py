import os
import glob
import fcntl
import array
from dataclasses import dataclass

from utils.constants import SUPPORTED_PIDS

REPORT_SIZE = 960
HIDIOCSFEATURE = lambda size: 0xC0004806 | (size << 16)
HIDIOCGFEATURE = lambda size: 0xC0004807 | (size << 16)

def supported_pid_in(uevent: str) -> str | None:
    """Return the supported PID named in a hidraw uevent, or None.

    Args:
        uevent (str): device udev event string

    Returns:
        str | None: the matching entry of SUPPORTED_PIDS, upper case
    """
    upper = uevent.upper()
    for pid in SUPPORTED_PIDS:
        if pid in upper:
            return pid
    return None


def is_pid_supported(uevent: str) -> bool:
    """Check if the machine PID is in the supported list."""
    return supported_pid_in(uevent) is not None


@dataclass(frozen=True)
class SpectrumDevice:
    """A detected Spectrum controller: its /dev node and USB product ID."""
    path: str
    pid: str


def detect_spectrum_device() -> SpectrumDevice | None:
    """Find the hidraw node of the ITE 8258 Spectrum responder (048d:<pid>)."""
    for hidraw in sorted(glob.glob('/sys/class/hidraw/hidraw*')):
        name = os.path.basename(hidraw)
        try:
            with open(f'{hidraw}/device/uevent', encoding='utf-8') as f:
                uevent = f.read()
            if '048D' not in uevent.upper():
                continue

            pid = supported_pid_in(uevent)
            if pid is None:
                continue

            with open(f'{hidraw}/device/report_descriptor', 'rb') as f:
                desc = f.read()
            if b'\x06\x89\xff' in desc:
                return SpectrumDevice(f'/dev/{name}', pid)
        except (IOError, OSError):
            continue
    return None


def find_spectrum_device() -> str | None:
    """Path of the Spectrum hidraw node, or None when there is none."""
    device = detect_spectrum_device()
    return device.path if device else None


def set_feature(dev, data):
    buf = array.array('B', data[:REPORT_SIZE].ljust(REPORT_SIZE, b'\x00'))
    fcntl.ioctl(dev, HIDIOCSFEATURE(REPORT_SIZE), buf)


def get_feature(dev, report_id=0x07):
    buf = array.array('B', [report_id] + [0] * (REPORT_SIZE - 1))
    fcntl.ioctl(dev, HIDIOCGFEATURE(REPORT_SIZE), buf)
    return bytes(buf)


def make_header(op_type, size=0xC0):
    return bytes([0x07, op_type, size & 0xFF, 0x03])


def make_request(op_type, payload=b'', size=0xC0):
    return (make_header(op_type, size) + payload).ljust(REPORT_SIZE, b'\x00')
