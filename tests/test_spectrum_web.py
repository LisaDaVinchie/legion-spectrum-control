"""Tests for the web server's HTTP routes, served over a fake backend."""

import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from models.registry import UnknownModelError
from utils.backend import SpectrumBackend
from web import spectrum_web


class FakeBackend(SpectrumBackend):
    """Records every call; behaviour is set through attributes."""

    def __init__(self):
        self.calls = []
        self.model_error = None
        self.raise_error = None

    def _record(self, name, *args):
        self.calls.append((name, *args))
        if self.raise_error:
            raise self.raise_error

    def model(self):
        if self.model_error:
            raise self.model_error
        return {"pid": 0xC197}

    def sensors(self):
        return {"ylogo": 1, "profile": "quiet"}

    def set_led(self, name, value):
        self._record("set_led", name, value)
        return name == "ylogo"

    def send_static_keys(self, key_colors):
        self._record("send_static_keys", key_colors)
        return True

    def send_effect_groups(self, groups):
        self._record("send_effect_groups", groups)
        return True

    def run_command(self, args):
        self._record("run_command", args)
        return True, "done"


@pytest.fixture(name="server")
def fixture_server():
    """The handler on a free localhost port, bound to a FakeBackend."""
    backend = FakeBackend()
    httpd = HTTPServer(("127.0.0.1", 0), spectrum_web.make_handler(backend))
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01},
                              daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", backend
    httpd.shutdown()
    httpd.server_close()


def _request(url, body=None):
    """(status, decoded JSON or raw bytes) of a GET, or of a POST when body is given."""
    data = None if body is None else json.dumps(body).encode()
    try:
        with urllib.request.urlopen(url, data=data, timeout=5) as response:
            status, raw = response.status, response.read()
            content_type = response.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        status, raw, content_type = e.code, e.read(), e.headers.get("Content-Type")
    return status, json.loads(raw) if content_type == "application/json" else raw


def test_parsers():
    assert spectrum_web.parse_hex_color("#ff8000") == (255, 128, 0)
    assert spectrum_web.parse_keycode("0x0042") == 0x42
    assert spectrum_web.parse_keycode(66) == 66
    assert spectrum_web.parse_static_keys({"keys": {"0x0001": "#010203"}}) == {1: (1, 2, 3)}
    assert spectrum_web.parse_effect_groups({"groups": [{"keys": ["0x0010"]}]}) == [
        ("static", 2, [], [0x10])]


def test_index_is_served(server):
    url, _ = server
    status, body = _request(url + "/")
    assert status == 200
    assert body == spectrum_web.HTML_PATH.read_bytes()


def test_get_sys_returns_the_sensors(server):
    url, _ = server
    assert _request(url + "/sys") == (200, {"ylogo": 1, "profile": "quiet"})


def test_get_model_and_unknown_model(server):
    url, backend = server
    assert _request(url + "/model") == (200, {"pid": 0xC197})
    backend.model_error = UnknownModelError("no device")
    assert _request(url + "/model") == (503, {"error": str(backend.model_error)})


def test_unknown_paths_are_404(server):
    url, _ = server
    assert _request(url + "/nope")[0] == 404
    assert _request(url + "/nope", {})[0] == 404


def test_post_sys_sets_the_led(server):
    url, backend = server
    assert _request(url + "/sys", {"led": "ylogo", "value": "1"}) == (200, {"ok": True})
    assert backend.calls == [("set_led", "ylogo", 1)]


def test_post_preview_parses_keys_and_colors(server):
    url, backend = server
    body = {"keys": {"0x0042": "#ff0000"}}
    assert _request(url + "/preview", body) == (200, {"ok": True})
    assert backend.calls == [("send_static_keys", {0x42: (255, 0, 0)})]


def test_post_effect_keys_parses_groups(server):
    url, backend = server
    body = {"groups": [{"effect": "rain", "speed": 3, "colors": ["#010203"],
                        "keys": ["0x0010", 17]}]}
    assert _request(url + "/effect-keys", body) == (200, {"ok": True})
    assert backend.calls == [("send_effect_groups", [("rain", 3, [(1, 2, 3)], [16, 17])])]


@pytest.mark.parametrize("path, body", [
    ("/preview", {"keys": {"0x0042": "#ff0000"}}),
    ("/effect-keys", {"groups": [{"keys": ["0x0010"]}]}),
])
def test_device_errors_are_reported_in_the_json(server, path, body):
    url, backend = server
    backend.raise_error = OSError("device busy")
    assert _request(url + path, body) == (200, {"ok": False, "err": "device busy"})


def test_bad_payload_is_reported_in_the_json(server):
    url, _ = server
    status, data = _request(url + "/preview", {"keys": {"0x0042": "#zz"}})
    assert status == 200 and data["ok"] is False


def test_post_api_splits_the_command(server):
    url, backend = server
    assert _request(url + "/api", {"cmd": "brightness 5"}) == (200, {"ok": True, "output": "done"})
    assert backend.calls == [("run_command", ["brightness", "5"])]


def test_post_api_failure_is_500(server):
    url, backend = server
    backend.raise_error = TimeoutError("timed out")
    assert _request(url + "/api", {"cmd": "status"}) == (500, {"ok": False, "output": "timed out"})
