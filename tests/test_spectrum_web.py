"""Tests for the web server's HTTP routes, served over a fake backend."""

import json
import re
import socket
import threading
import urllib.error
import urllib.request

import pytest

from models.registry import UnknownModelError
from utils.backend import DeviceNotFoundError
from web import spectrum_web


@pytest.fixture(name="server")
def fixture_server(backend):
    """The handler on a free localhost port, bound to the FakeBackend."""
    httpd = spectrum_web.make_server("127.0.0.1", 0, backend)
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


def test_every_element_the_page_script_looks_up_exists():
    page = spectrum_web.HTML_PATH.read_text(encoding="utf-8")
    used = set(re.findall(r"getElementById\('([^']+)'\)", page))
    assert {"keyboard", "kb-stage"} <= used
    assert used <= set(re.findall(r'\bid="([^"]+)"', page))


def test_an_idle_connection_does_not_block_other_requests(server):
    url, _ = server
    with socket.create_connection(("127.0.0.1", int(url.rsplit(":", 1)[1]))):
        assert _request(url + "/sys")[0] == 200


def test_hover_preview_is_off_by_default():
    page = spectrum_web.HTML_PATH.read_text(encoding="utf-8")
    assert "let hoverPreview = false;" in page
    checkbox = re.search(r'<input[^>]*id="hover-preview"[^>]*>', page)
    assert checkbox and "checked" not in checkbox[0].replace("this.checked", "")


def test_hovering_a_zone_previews_it_on_the_drawing_only():
    page = spectrum_web.HTML_PATH.read_text(encoding="utf-8")
    assert "addEventListener('mouseenter', () => setHoveredZone({" in page
    assert "addEventListener('mouseleave', () => setHoveredZone(null))" in page
    assert ".kb-key:not(.zone-strip):hover {" in page   # no rectangle around the zone
    body = re.search(r"function setHoveredZone\(zone\) \{(.*?)\n        \}", page, re.S)
    assert body and "preview" not in body[1] and "zoneColors" not in body[1]


def test_get_sys_returns_the_sensors(server):
    url, _ = server
    assert _request(url + "/sys") == (200, {"ylogo": 1, "profile": "quiet"})


def test_get_model_and_unknown_model(server):
    url, backend = server
    assert _request(url + "/model") == (200, {"pid": "C197"})
    backend.model_error = UnknownModelError("no device")
    assert _request(url + "/model") == (503, {"error": str(backend.model_error)})


@pytest.mark.parametrize("path, method", [("/sys", "sensors"), ("/model", "model")])
def test_unreachable_backend_reads_are_503_with_the_reason(server, monkeypatch, path, method):
    url, backend = server

    def unreachable():
        raise OSError("spectrum-daemon is not available")

    monkeypatch.setattr(backend, method, unreachable)
    assert _request(url + path) == (503, {"error": "spectrum-daemon is not available"})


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


def test_post_api_runs_the_command_on_the_backend(server):
    url, backend = server
    assert _request(url + "/api", {"cmd": "brightness 5"}) == (
        200, {"ok": True, "output": "Brightness: 5"})
    assert backend.calls == [("set_brightness", 5)]


@pytest.mark.parametrize("error", [
    ValueError("bad"), DeviceNotFoundError(), UnknownModelError("C000"), OSError("busy"),
])
def test_post_api_expected_errors_answer_ok_false(server, error):
    url, backend = server
    backend.raise_error = error
    assert _request(url + "/api", {"cmd": "white"}) == (
        200, {"ok": False, "output": str(error)})


def test_post_api_reports_the_effects_a_command_set(server):
    url, _ = server
    _, data = _request(url + "/api", {"cmd": "multi keyboard:rain:cyan"})
    assert data["ok"] is True
    assert [(e["zone"], e["effect"], e["colors"]) for e in data["effects"]] == [
        ("keyboard", "rain", [[0, 255, 255]])]


def test_post_api_rejects_unknown_commands(server):
    url, backend = server
    status, data = _request(url + "/api", {"cmd": "rm -rf /"})
    assert status == 200 and data["ok"] is False
    assert data["output"].startswith("Unknown command: rm")
    assert not backend.calls


def test_post_api_unexpected_error_is_500(server):
    url, backend = server
    backend.raise_error = RuntimeError("boom")
    assert _request(url + "/api", {"cmd": "status"}) == (500, {"ok": False, "output": "boom"})


def test_defaults_listen_on_loopback_and_pick_the_backend_automatically():
    args = spectrum_web.parse_args([])
    assert (args.host, args.port, args.backend) == ("127.0.0.1", spectrum_web.PORT, "auto")


def test_make_server_on_port_zero_picks_a_free_port(backend):
    server = spectrum_web.make_server("127.0.0.1", 0, backend)
    try:
        assert server.server_address[1] != 0
        assert server.RequestHandlerClass.backend is backend
    finally:
        server.server_close()
