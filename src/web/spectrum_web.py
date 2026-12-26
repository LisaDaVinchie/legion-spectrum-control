#!/usr/bin/env python3
"""
Web UI for Lenovo Legion Gen 10 Spectrum Lighting Controller.
Run from src/ with: python3 -m web.spectrum_web [--backend auto|local|dbus]
Then open http://localhost:5555

The request handler only translates HTTP to SpectrumBackend calls; which
backend drives the hardware is chosen in main(): in-process as root
(LocalBackend), otherwise through spectrum-daemon (DBusBackend).
"""

import argparse
import http.server
import json
import os
import sys
from pathlib import Path

from models.registry import UnknownModelError
from utils.backend import RGB, DeviceNotFoundError, LocalBackend, SpectrumBackend
from web.commands import run_command

PORT = 5555
DEFAULT_HOST = '127.0.0.1'
LOOPBACK_HOSTS = ('127.0.0.1', 'localhost', '::1')
BACKENDS = ('auto', 'local', 'dbus')
HTML_PATH = Path(__file__).resolve().parent.parent / 'pages' / 'index.html'


def parse_hex_color(value: str) -> RGB:
    """'#RRGGBB' (the '#' is optional) as an (r, g, b) tuple."""
    h = value.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def parse_keycode(value) -> int:
    """A keycode sent as an int or as a hex string ('0x0042' or '0042')."""
    return int(value, 16) if isinstance(value, str) else int(value)


def parse_effect_groups(body: dict) -> list:
    """{groups: [{effect, speed, colors: ['#RRGGBB'], keys: ['0xNNNN']}]} as effect groups."""
    return [
        (g.get('effect', 'static'), g.get('speed', 2),
         [parse_hex_color(c) for c in g.get('colors', [])],
         [parse_keycode(k) for k in g.get('keys', [])])
        for g in body.get('groups', [])
    ]


def parse_static_keys(body: dict) -> dict:
    """{keys: {'0x0042': '#ff0000', ...}} as {keycode: (r, g, b)}."""
    return {parse_keycode(code): parse_hex_color(color)
            for code, color in body.get('keys', {}).items()}


class Handler(http.server.BaseHTTPRequestHandler):
    """Serves the page and its JSON API on top of a SpectrumBackend."""

    backend: SpectrumBackend  # set by make_handler()

    def log_message(self, *args):  # pylint: disable=arguments-differ
        pass  # quiet

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def _read_json(self) -> dict:
        length = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(length)) if length else {}

    def _send_unavailable_as_503(self, read):
        """Send read()'s result, or {'error'} with 503 when it cannot be read.

        An unknown model, or a daemon that is not installed or not reachable
        (OSError, from DBusBackend), is a state the page shows, not a crash.
        """
        try:
            self._send_json(read())
        except (UnknownModelError, OSError) as e:
            self._send_json({'error': str(e)}, 503)

    def do_GET(self):  # pylint: disable=invalid-name
        """Page, sensor readings and model layout."""
        if self.path in ('/', '/index.html'):
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_PATH.read_bytes())
        elif self.path == '/sys':
            self._send_unavailable_as_503(self.backend.sensors)
        elif self.path == '/model':
            self._send_unavailable_as_503(self.backend.model)
        elif self.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def do_POST(self):  # pylint: disable=invalid-name
        """LED writes, key previews, effect groups and CLI commands."""
        routes = {
            '/sys': self._post_sys,
            '/effect-keys': self._post_effect_keys,
            '/preview': self._post_preview,
            '/api': self._post_api,
        }
        route = routes.get(self.path)
        if route is None:
            self.send_error(404)
            return
        route(self._read_json())

    def _post_sys(self, body):
        led, value = body.get('led', ''), int(body.get('value', 0))
        self._send_json({'ok': self.backend.set_led(led, value)})

    def _post_effect_keys(self, body):
        # A bad payload or a device error is reported in the JSON, not as a
        # crashed request, so the page can show it.
        try:
            ok = self.backend.send_effect_groups(parse_effect_groups(body))
            self._send_json({'ok': ok})
        except Exception as e:  # pylint: disable=broad-exception-caught
            self._send_json({'ok': False, 'err': str(e)})

    def _post_preview(self, body):
        try:
            ok = self.backend.send_static_keys(parse_static_keys(body))
            self._send_json({'ok': ok})
        except Exception as e:  # pylint: disable=broad-exception-caught
            self._send_json({'ok': False, 'err': str(e)})

    def _post_api(self, body):
        # A rejected command or a missing device is an answer for the page
        # (ok: false); anything else is a server error, still as JSON.
        try:
            self._send_json({'ok': True, 'output': run_command(self.backend, body.get('cmd', ''))})
        except (ValueError, DeviceNotFoundError, UnknownModelError, OSError) as e:
            self._send_json({'ok': False, 'output': str(e)})
        except Exception as e:  # pylint: disable=broad-exception-caught
            self._send_json({'ok': False, 'output': str(e)}, 500)


def make_handler(backend: SpectrumBackend) -> type[Handler]:
    """A Handler class bound to backend (HTTPServer instantiates it per request)."""
    return type('BoundHandler', (Handler,), {'backend': backend})


def parse_args(argv=None) -> argparse.Namespace:
    """Command-line options of spectrum-web."""
    parser = argparse.ArgumentParser(
        prog='spectrum-web', description="Web UI for Legion Spectrum lighting.")
    parser.add_argument('--host', default=DEFAULT_HOST,
                        help="address to listen on (default %(default)s; 0.0.0.0 lets "
                             "anyone on the network change the lighting)")
    parser.add_argument('--port', type=int, default=PORT, help="default %(default)s")
    parser.add_argument('--backend', choices=BACKENDS, default='auto',
                        help="'local' drives the hardware in-process (needs root), 'dbus' "
                             "asks spectrum-daemon; 'auto' (default) picks local as root, "
                             "dbus otherwise")
    return parser.parse_args(argv)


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


def make_server(host: str, port: int, backend: SpectrumBackend) -> http.server.HTTPServer:
    """An HTTP server for the web UI on backend; port 0 picks a free port."""
    return http.server.HTTPServer((host, port), make_handler(backend))


def main(argv=None):
    """Serve the web UI on the chosen address and backend until interrupted."""
    args = parse_args(argv)
    kind = resolve_backend_kind(args.backend, os.geteuid())
    if kind == 'dbus' and args.host not in LOOPBACK_HOSTS:
        print(f"Warning: listening on {args.host} lets anyone who can reach it change "
              "the lighting with your polkit rights.")
    server = make_server(args.host, args.port, create_backend(kind))
    print(f"Legion Spectrum Control ({kind} backend) running at "
          f"http://{args.host}:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()


if __name__ == '__main__':
    main()
