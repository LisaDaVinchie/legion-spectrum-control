"""Tests for the daemon's method table, argument checks and polkit gate."""

import asyncio
import json

import pytest
from dbus_fast import DBusError, ErrorType

from dbus_service import service as svc
from dbus_service.authorizer import Authorizer
from models.registry import UnknownModelError
from utils.backend import DeviceNotFoundError

SENDER = ':1.42'


class FakeAuthorizer(Authorizer):
    """Allows or denies everything; records what it was asked."""

    def __init__(self, allow=True):
        self.allow = allow
        self.asked = []

    async def is_authorized(self, sender, action):
        self.asked.append((sender, action))
        return self.allow


def _call(service, member, *args):
    signature = svc.METHODS[member].in_signature if member in svc.METHODS else ''
    return asyncio.run(service.call(SENDER, member, signature, list(args)))


def _error(service, member, *args):
    with pytest.raises(DBusError) as info:
        _call(service, member, *args)
    return info.value


@pytest.fixture(name="service")
def fixture_service(backend):
    return svc.SpectrumService(backend, FakeAuthorizer())


@pytest.mark.parametrize("member, expected", [
    ("GetModel", {"pid": "C197"}),
    ("GetSensors", {"ylogo": 1, "profile": "quiet"}),
    ("GetStatus", {"brightness": 5, "profile": 2, "logo": True}),
])
def test_read_methods_return_json_without_asking_polkit(service, member, expected):
    signature, body = _call(service, member)
    assert signature == "s" and json.loads(body[0]) == expected
    assert not service.authorizer.asked


def test_every_write_method_needs_the_control_action():
    writes = {name for name, m in svc.METHODS.items() if m.action}
    assert writes == {"SetLed", "SetStaticKeys", "SetEffectGroups", "ApplyPreset",
                      "ApplyZoneEffects", "SetBrightness", "SetLogo"}
    assert {svc.METHODS[name].action for name in writes} == {svc.CONTROL_ACTION}


def test_denied_caller_never_reaches_the_backend(backend):
    authorizer = FakeAuthorizer(allow=False)
    service = svc.SpectrumService(backend, authorizer)
    assert _error(service, "SetBrightness", 3).type == ErrorType.ACCESS_DENIED.value
    assert authorizer.asked == [(SENDER, svc.CONTROL_ACTION)]
    assert not backend.calls


def test_unknown_method_and_wrong_signature(service):
    assert _error(service, "Reboot").type == ErrorType.UNKNOWN_METHOD.value
    with pytest.raises(DBusError) as info:
        asyncio.run(service.call(SENDER, "SetBrightness", "s", ["5"]))
    assert info.value.type == ErrorType.INVALID_ARGS.value


def test_writes_convert_dbus_structs_to_backend_tuples(service, backend):
    assert _call(service, "SetLed", "ylogo", 1) == ("b", [True])
    assert _call(service, "SetStaticKeys", {0x42: [255, 0, 0]}) == ("b", [True])
    assert _call(service, "SetEffectGroups", [["rain", 3, [[1, 2, 3]], [16]]]) == ("b", [True])
    assert _call(service, "ApplyPreset", "white") == ("s", ["white applied"])
    assert _call(service, "ApplyZoneEffects", [["keyboard", "static", [[9, 9, 9]], 0, 0, 0]]) == (
        "", [])
    assert _call(service, "SetBrightness", 9) == ("", [])
    assert _call(service, "SetLogo", False) == ("", [])
    assert backend.calls == [
        ("set_led", "ylogo", 1),
        ("send_static_keys", {0x42: (255, 0, 0)}),
        ("send_effect_groups", [("rain", 3, [(1, 2, 3)], [16])]),
        ("apply_preset", "white"),
        ("apply_zone_effects", [("keyboard", "static", [(9, 9, 9)], 0, 0, 0)]),
        ("set_brightness", 9),
        ("set_logo", False),
    ]


@pytest.mark.parametrize("member, args", [
    ("SetLed", ("kbd", 1)),
    ("SetLed", ("ylogo", 256)),
    ("SetStaticKeys", ({code: [0, 0, 0] for code in range(svc.MAX_KEYS + 1)},)),
    ("SetEffectGroups", ([["sparkle", 1, [], [1]]],)),
    ("SetEffectGroups", ([["rain", 4, [], [1]]],)),
    ("SetEffectGroups", ([["static", 0, [], [1]]] * (svc.MAX_GROUPS + 1),)),
    ("SetEffectGroups", ([["static", 0, [], list(range(svc.MAX_KEYS + 1))]],)),
    ("ApplyPreset", ("disco",)),
    ("ApplyZoneEffects", ([],)),
    ("ApplyZoneEffects", ([["keyboard", "static", [], 0, 5, 0]],)),
    ("ApplyZoneEffects", ([["keyboard", "static", [], 0, 0, 3]],)),
    ("ApplyZoneEffects", ([["keyboard", "static", [], 0, 0, 0]] * (svc.MAX_ZONE_SPECS + 1),)),
    ("SetBrightness", (10,)),
])
def test_bad_arguments_are_rejected_before_the_backend(service, backend, member, args):
    assert _error(service, member, *args).type == ErrorType.INVALID_ARGS.value
    assert not backend.calls


@pytest.mark.parametrize("raised, error_type", [
    (DeviceNotFoundError(), svc.ERROR_DEVICE_NOT_FOUND),
    (UnknownModelError("C000"), svc.ERROR_UNKNOWN_MODEL),
    (ValueError("no lid logo"), ErrorType.INVALID_ARGS.value),
    (PermissionError(13, "Permission denied"), ErrorType.FAILED.value),
])
def test_backend_errors_become_dbus_errors(service, backend, raised, error_type):
    backend.raise_error = raised
    error = _error(service, "SetLogo", True)
    assert error.type == error_type
    assert "Traceback" not in error.text
