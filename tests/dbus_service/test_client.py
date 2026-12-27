"""Tests for DBusBackend against the daemon's service on a private bus."""

import json
import threading
import urllib.request

import pytest
from dbus_fast.constants import ErrorType

from dbus_service import client as dbus_client
from dbus_service.client import DBusBackend, error_from_reply
from dbus_service.service import ERROR_DEVICE_NOT_FOUND, ERROR_UNKNOWN_MODEL
from models.registry import UnknownModelError
from utils.backend import DeviceNotFoundError, SpectrumBackend
from web import spectrum_web


@pytest.fixture(name="client")
def fixture_client(daemon):
    """A DBusBackend connected to the private bus the daemon serves."""
    backend = DBusBackend(bus_address=daemon, timeout=5)
    yield backend
    backend.close()


@pytest.mark.parametrize("name, text, expected", [
    (ErrorType.INVALID_ARGS.value, "bad", ValueError),
    (ErrorType.ACCESS_DENIED.value, "no", PermissionError),
    (ERROR_DEVICE_NOT_FOUND, "gone", DeviceNotFoundError),
    (ERROR_UNKNOWN_MODEL, "which?", UnknownModelError),
    (ErrorType.SERVICE_UNKNOWN.value, "nobody", OSError),
    (ErrorType.FAILED.value, "io", OSError),
])
def test_error_from_reply(name, text, expected):
    assert isinstance(error_from_reply(name, text), expected)


def test_unknown_model_keeps_the_daemons_message():
    assert str(error_from_reply(ERROR_UNKNOWN_MODEL, "No model for C000")) == "No model for C000"


def test_daemon_not_running_names_the_installer():
    hint = str(error_from_reply(ErrorType.SERVICE_UNKNOWN.value, "x"))
    assert "legion-spectrum-control package" in hint and "packaging/install.sh" in hint


def test_client_is_a_spectrum_backend():
    assert issubclass(DBusBackend, SpectrumBackend)


def test_read_methods_round_trip(client):
    assert client.model() == {"pid": "C197"}
    assert client.sensors() == {"ylogo": 1, "profile": "quiet"}
    assert client.device_status() == {"brightness": 5, "profile": 2, "logo": True}


def test_write_methods_round_trip(client, backend):
    assert client.set_led("ylogo", 1) is True
    assert client.send_static_keys({0x42: (255, 0, 0)}) is True
    assert client.send_effect_groups([("rain", 3, [(1, 2, 3)], [16, 17])]) is True
    assert client.apply_preset("rgb") == "rgb applied"
    client.apply_zone_effects([("keyboard", "static", [(9, 9, 9)], 0, 0, 0)])
    client.set_brightness(4)
    client.set_logo(True)
    assert [call for call in backend.calls if call[0] != "device_status"] == [
        ("set_led", "ylogo", 1),
        ("send_static_keys", {0x42: (255, 0, 0)}),
        ("send_effect_groups", [("rain", 3, [(1, 2, 3)], [16, 17])]),
        ("apply_preset", "rgb"),
        ("apply_zone_effects", [("keyboard", "static", [(9, 9, 9)], 0, 0, 0)]),
        ("set_brightness", 4),
        ("set_logo", True),
    ]


def test_errors_come_back_as_backend_exceptions(client, backend, authorizer):
    with pytest.raises(ValueError):
        client.set_brightness(10)  # rejected by the daemon
    with pytest.raises(ValueError):
        client.set_brightness(-1)  # cannot be sent as a D-Bus uint
    backend.model_error = UnknownModelError("C000")
    with pytest.raises(UnknownModelError, match="C000"):
        client.model()
    backend.raise_error = DeviceNotFoundError()
    with pytest.raises(DeviceNotFoundError):
        client.set_logo(True)
    authorizer.allow = False
    with pytest.raises(PermissionError):
        client.apply_preset("white")


def test_missing_daemon_is_an_os_error(bus_address):
    client = DBusBackend(bus_address=bus_address, timeout=5)
    try:
        with pytest.raises(OSError, match="not available"):
            client.device_status()
    finally:
        client.close()


def test_close_stops_the_client_thread(daemon):
    client = DBusBackend(bus_address=daemon, timeout=5)
    client.close()
    assert not client._thread.is_alive()  # pylint: disable=protected-access


def test_connect_failure_leaves_no_thread_behind(tmp_path):
    started = threading.active_count()
    with pytest.raises(OSError):
        DBusBackend(bus_address=f"unix:path={tmp_path}/no-bus", timeout=5)
    assert threading.active_count() == started


def test_default_timeout_leaves_room_for_a_password_dialog():
    assert dbus_client.CALL_TIMEOUT_S >= 60


def test_web_ui_on_the_dbus_backend_end_to_end(client, backend):
    server = spectrum_web.make_server("127.0.0.1", 0, client)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01},
                              daemon=True)
    thread.start()
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_address[1]}/api",
            data=json.dumps({"cmd": "brightness 3"}).encode(), method="POST")
        with urllib.request.urlopen(request, timeout=5) as response:
            assert json.loads(response.read()) == {"ok": True, "output": "Brightness: 3"}
    finally:
        server.shutdown()
        server.server_close()
    assert backend.calls == [("set_brightness", 3)]
