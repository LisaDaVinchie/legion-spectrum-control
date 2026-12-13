#!/usr/bin/env python3
"""
Web UI for Lenovo Legion Gen 10 Spectrum Lighting Controller.
Run from src/ with: sudo python3 -m web.spectrum_web
Then open http://localhost:5555
"""

import glob
import http.server
import json
import os
import subprocess
import sys
from pathlib import Path

from models.registry import UnknownModelError
from web.hid_preview import send_effect_groups, send_static_keys
from web.model_payload import detected_model, model_payload

PORT = 5555
SRC_DIR = Path(__file__).resolve().parent.parent
CLI_MODULE = 'cli.spectrum_ctl'
HTML_PATH = SRC_DIR / 'pages' / 'index.html'


SYSFS_LEDS = {
    'ylogo': '/sys/class/leds/platform::ylogo/brightness',
    'ioport': '/sys/class/leds/platform::ioport/brightness',
    'kbd_backlight': '/sys/class/leds/platform::kbd_backlight/brightness',
}

def read_sysfs(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception:
        return None

def write_sysfs(path, value):
    try:
        with open(path, 'w') as f:
            f.write(str(value))
        return True
    except Exception:
        return False

def find_legion_hwmon():
    for d in glob.glob('/sys/class/hwmon/hwmon*/'):
        name = read_sysfs(d + 'name')
        if name == 'legion_hwmon':
            return d
    return None


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # quiet

    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_PATH.read_bytes())
        elif self.path == '/sys':
            data = {}
            for name, path in SYSFS_LEDS.items():
                v = read_sysfs(path)
                data[name] = int(v) if v and v.isdigit() else 0
            data['profile'] = read_sysfs('/sys/firmware/acpi/platform_profile') or ''
            hwmon = find_legion_hwmon()
            if hwmon:
                for i, key in [(1, 'fan1'), (2, 'fan2'), (3, 'fan3')]:
                    v = read_sysfs(hwmon + f'fan{i}_input')
                    data[key] = int(v) if v and v.isdigit() else None
                for i, key in [(1, 'cpu_temp'), (2, 'gpu_temp')]:
                    v = read_sysfs(hwmon + f'temp{i}_input')
                    data[key] = round(int(v) / 1000, 1) if v and v.isdigit() else None
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
        elif self.path == '/model':
            try:
                status, data = 200, model_payload(detected_model())
            except UnknownModelError as e:
                status, data = 503, {'error': str(e)}
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
        elif self.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == '/sys':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length)) if length else {}
            led = body.get('led', '')
            value = body.get('value', 0)
            ok = False
            if led in SYSFS_LEDS:
                ok = write_sysfs(SYSFS_LEDS[led], int(value))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': ok}).encode())
            return
        if self.path == '/effect-keys':
            # Per-key-group effects: {groups: [{effect, speed, colors:["#RRGGBB"], keys:["0xNNNN"]}]}
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length)) if length else {}
            try:
                groups = []
                for g in body.get('groups', []):
                    ename = g.get('effect', 'static')
                    speed = g.get('speed', 2)
                    colors = []
                    for c in g.get('colors', []):
                        h = c.lstrip('#')
                        colors.append((int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)))
                    codes = []
                    for k in g.get('keys', []):
                        codes.append(int(k, 16) if isinstance(k, str) else int(k))
                    groups.append((ename, speed, colors, codes))
                ok = send_effect_groups(groups)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': ok}).encode())
            except Exception as e:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': False, 'err': str(e)}).encode())
            return
        if self.path == '/preview':
            # Fast HID preview — no subprocess, direct ioctl
            # Body: {"keys": {"0x0042": "#ff0000", ...}}
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length)) if length else {}
            keys = body.get('keys', {})
            try:
                key_map = {}
                for code_str, hex_color in keys.items():
                    code = int(code_str, 16) if code_str.startswith('0x') else int(code_str)
                    h = hex_color.lstrip('#')
                    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
                    key_map[code] = (r, g, b)
                ok = send_static_keys(key_map)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': ok}).encode())
            except Exception as e:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': False, 'err': str(e)}).encode())
            return
        if self.path == '/api':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length)) if length else {}
            cmd = body.get('cmd', '')

            try:
                result = subprocess.run(
                    [sys.executable, '-m', CLI_MODULE] + cmd.split(),
                    capture_output=True, text=True, timeout=10,
                    cwd=SRC_DIR, check=False,
                )
                output = (result.stdout + result.stderr).strip()
                # Strip the "Using device:" line
                lines = [l for l in output.split('\n') if not l.startswith('Using device:')]
                output = '\n'.join(lines)
                ok = result.returncode == 0

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': ok, 'output': output}).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': False, 'output': str(e)}).encode())
        else:
            self.send_error(404)


def main():
    if os.geteuid() != 0:
        print("This needs root for hidraw access. Run from src/ with: sudo python3 -m web.spectrum_web")
        sys.exit(1)

    server = http.server.HTTPServer(('0.0.0.0', PORT), Handler)
    print(f"Legion Spectrum Control running at http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()


if __name__ == '__main__':
    main()
