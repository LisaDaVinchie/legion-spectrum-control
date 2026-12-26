"""Which SpectrumBackend an entry point uses: in-process as root, else the daemon.

Shared by spectrum-ctl, spectrum-web and spectrum-desktop, so all three pick
the backend by the same rule and fail with the same hints.
"""

import os
import sys

from utils.backend import LocalBackend, SpectrumBackend

BACKENDS = ('auto', 'local', 'dbus')


def resolve_backend_kind(choice: str, euid: int) -> str:
    """'local' or 'dbus' for a --backend choice and the effective user id."""
    if choice == 'auto':
        return 'local' if euid == 0 else 'dbus'
    return choice


def create_backend(kind: str) -> SpectrumBackend:
    """The backend of that kind; exits with a hint when it cannot work."""
    if kind == 'local':
        if os.geteuid() != 0:
            sys.exit("The local backend needs root for hidraw access: run with sudo, "
                     "or use --backend dbus with spectrum-daemon installed.")
        return LocalBackend()
    try:
        # dbus-fast is the optional 'daemon' extra: imported only when used.
        from dbus_service.client import DBusBackend  # pylint: disable=import-outside-toplevel
    except ImportError as e:
        sys.exit(f"The dbus backend needs the 'daemon' extra "
                 f"(pip install '.[daemon]'): {e}")
    try:
        return DBusBackend()
    except OSError as e:
        sys.exit(f"Cannot reach the system bus: {e}")
