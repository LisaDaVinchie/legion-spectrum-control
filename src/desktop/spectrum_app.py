#!/usr/bin/env python3
"""
Desktop app for Legion Spectrum lighting: the web UI in a native window.
Run from src/ with: python3 -m desktop.spectrum_app

Starts the web server on 127.0.0.1 on a free port, in a background thread,
and shows it in a pywebview window (GTK WebKit on Linux). Without root the
server talks to spectrum-daemon over D-Bus, so the app never needs sudo.
Closing the window stops the server and releases the backend.
"""

import argparse
import os
import sys
import threading

from utils.backend import SpectrumBackend
from utils.commands import BACKENDS, create_backend, resolve_backend_kind
from web.spectrum_web import make_server

APP_ID = 'io.github.lisadavinchie.LegionSpectrum'
TITLE = 'Legion Spectrum Control'
HOST = '127.0.0.1'
WINDOW_SIZE = (1280, 860)
MIN_WINDOW_SIZE = (900, 600)
MISSING_GUI_HINT = (
    "The desktop app needs the 'desktop' extra: pip install '.[desktop]' "
    "(PyGObject builds against: sudo apt install libgirepository-2.0-dev "
    "libcairo2-dev pkg-config)"
)


def parse_args(argv=None) -> argparse.Namespace:
    """Command-line options of spectrum-desktop."""
    parser = argparse.ArgumentParser(
        prog='spectrum-desktop', description="Desktop app for Legion Spectrum lighting.")
    parser.add_argument('--backend', choices=BACKENDS, default='auto',
                        help="as for spectrum-web; 'auto' (default) uses spectrum-daemon "
                             "unless run as root")
    parser.add_argument('--debug', action='store_true',
                        help="enable the web inspector in the window")
    return parser.parse_args(argv)


def set_app_id() -> None:
    """Name the process after APP_ID, so the desktop shows the app's icon.

    GNOME on Wayland matches a window to its .desktop file by this name.
    Skipped when PyGObject is missing (e.g. another pywebview GUI).
    """
    try:
        from gi.repository import GLib  # pylint: disable=import-outside-toplevel
    except ImportError:
        return
    GLib.set_prgname(APP_ID)


def run(webview, backend: SpectrumBackend, debug: bool = False) -> None:
    """Serve the UI on backend and block until the window is closed.

    webview: the pywebview module (passed in so tests can replace it).
    """
    server = make_server(HOST, 0, backend)
    thread = threading.Thread(target=server.serve_forever, name='spectrum-web', daemon=True)
    thread.start()
    try:
        webview.create_window(TITLE, f'http://{HOST}:{server.server_address[1]}/',
                              width=WINDOW_SIZE[0], height=WINDOW_SIZE[1],
                              min_size=MIN_WINDOW_SIZE)
        webview.start(debug=debug)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        backend.close()


def main(argv=None):
    """Open the desktop window until it is closed."""
    args = parse_args(argv)
    try:
        # pywebview is the optional 'desktop' extra: imported only when used.
        import webview  # pylint: disable=import-outside-toplevel
    except ImportError as e:
        sys.exit(f"{MISSING_GUI_HINT}: {e}")
    set_app_id()
    run(webview, create_backend(resolve_backend_kind(args.backend, os.geteuid())),
        debug=args.debug)


if __name__ == '__main__':
    main()
