#!/usr/bin/env python3
"""
Web UI for Lenovo Legion Gen 10 Spectrum Lighting Controller.
Run from src/ with: sudo python3 -m web.spectrum_web
Then open http://localhost:5555

The request handler only translates HTTP to SpectrumBackend calls; which
backend drives the hardware is chosen in main().
"""

import http.server
import json
import os
import sys
from pathlib import Path

from models.registry import UnknownModelError
from utils.backend import RGB, DeviceNotFoundError, LocalBackend, SpectrumBackend
from web.commands import run_command

PORT = 5555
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

    def do_GET(self):  # pylint: disable=invalid-name
        """Page, sensor readings and model layout."""
        if self.path in ('/', '/index.html'):
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_PATH.read_bytes())
        elif self.path == '/sys':
            self._send_json(self.backend.sensors())
        elif self.path == '/model':
            try:
                self._send_json(self.backend.model())
            except UnknownModelError as e:
                self._send_json({'error': str(e)}, 503)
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


def main():
    """Serve the web UI on PORT, driving the hardware in-process."""
    if os.geteuid() != 0:
        print("This needs root for hidraw access. "
              "Run from src/ with: sudo python3 -m web.spectrum_web")
        sys.exit(1)

    server = http.server.HTTPServer(('0.0.0.0', PORT), make_handler(LocalBackend()))
    print(f"Legion Spectrum Control running at http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()


if __name__ == '__main__':
    main()
