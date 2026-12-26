"""Tests for the bus glue: unit tests on fake messages, and a real private bus."""

import asyncio
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest
from dbus_fast import DBusError, Message, MessageType
from dbus_fast.aio import MessageBus
from dbus_fast.constants import ErrorType, MessageFlag, RequestNameReply

from dbus_service.authorizer import Authorizer
from dbus_service.bus import MessageHandler, introspection_xml
from dbus_service.service import BUS_NAME, INTERFACE, METHODS, OBJECT_PATH, SpectrumService


class AllowIf(Authorizer):
    """Allows while .allow is true."""

    def __init__(self):
        self.allow = True

    async def is_authorized(self, sender, action):
        return self.allow


class FakeBus:
    """Collects the messages the handler sends."""

    def __init__(self):
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)


def _call_msg(member, signature='', body=(), path=OBJECT_PATH, interface=INTERFACE, **kw):
    return Message(path=path, interface=interface, member=member, signature=signature,
                   body=list(body), sender=':1.9', serial=11, **kw)


def _handle(backend, msg):
    """(handler's return value, messages sent) for one message."""
    bus = FakeBus()
    handler = MessageHandler(bus, SpectrumService(backend, AllowIf()))

    async def run():
        result = handler(msg)
        await asyncio.gather(*handler._tasks)  # pylint: disable=protected-access
        return result

    return asyncio.run(run()), bus.sent


def test_introspection_lists_every_method_with_its_signature():
    root = ET.fromstring(introspection_xml())
    iface = next(i for i in root.iter('interface') if i.get('name') == INTERFACE)
    methods = {m.get('name'): m for m in iface.iter('method')}
    assert set(methods) == set(METHODS)
    args = [a.get('type') for a in methods['SetEffectGroups'].iter('arg')]
    assert args == ['a(sua(yyy)aq)', 'b']


@pytest.mark.parametrize("msg", [
    _call_msg('GetStatus', path='/other'),
    _call_msg('Ping', interface='org.example.Other'),
    Message(message_type=MessageType.SIGNAL, path=OBJECT_PATH, interface=INTERFACE,
            member='Changed', serial=3),
])
def test_messages_for_others_are_left_alone(backend, msg):
    assert _handle(backend, msg) == (None, [])


def test_introspect_is_answered_inline(backend):
    result, sent = _handle(backend, _call_msg(
        'Introspect', interface='org.freedesktop.DBus.Introspectable'))
    assert result.body == [introspection_xml()] and not sent


def test_method_call_is_answered_by_the_task(backend):
    result, sent = _handle(backend, _call_msg('GetStatus'))
    assert result is True
    (reply,) = sent
    assert (reply.message_type, reply.reply_serial, reply.destination) == (
        MessageType.METHOD_RETURN, 11, ':1.9')
    assert json.loads(reply.body[0])["brightness"] == 5


def test_dbus_errors_and_crashes_become_error_replies(backend):
    _, (reply,) = _handle(backend, _call_msg('SetBrightness', 'u', [99]))
    assert reply.error_name == ErrorType.INVALID_ARGS.value
    backend.raise_error = RuntimeError("secret /root/path")
    _, (reply,) = _handle(backend, _call_msg('SetBrightness', 'u', [1]))
    assert reply.error_name == ErrorType.FAILED.value
    assert reply.body == ["Internal error: RuntimeError"]


def test_no_reply_expected_sends_nothing(backend):
    _, sent = _handle(backend, _call_msg('SetBrightness', 'u', [1],
                                         flags=MessageFlag.NO_REPLY_EXPECTED))
    assert not sent and backend.calls == [("set_brightness", 1)]


# --- integration: a private dbus-daemon, the real dbus-fast client ----------

@pytest.fixture(name="bus_address")
def fixture_bus_address():
    """Address of a throwaway session-type dbus-daemon."""
    if shutil.which('dbus-daemon') is None:
        pytest.skip("dbus-daemon is not installed")
    with subprocess.Popen(['dbus-daemon', '--session', '--nofork', '--print-address=1'],
                          stdout=subprocess.PIPE, text=True) as daemon:
        try:
            yield daemon.stdout.readline().strip()
        finally:
            daemon.terminate()


def test_client_proxy_round_trip(bus_address, backend):
    authorizer = AllowIf()

    async def run():
        server = await MessageBus(bus_address=bus_address).connect()
        server.add_message_handler(MessageHandler(server, SpectrumService(backend, authorizer)))
        assert await server.request_name(BUS_NAME) == RequestNameReply.PRIMARY_OWNER
        client = await MessageBus(bus_address=bus_address).connect()
        try:
            node = await client.introspect(BUS_NAME, OBJECT_PATH)
            proxy = client.get_proxy_object(BUS_NAME, OBJECT_PATH, node).get_interface(INTERFACE)
            status = json.loads(await proxy.call_get_status())
            await proxy.call_set_static_keys({0x42: [255, 0, 0]})
            authorizer.allow = False
            with pytest.raises(DBusError) as denied:
                await proxy.call_set_brightness(3)
            return status, denied.value.type
        finally:
            client.disconnect()
            server.disconnect()

    status, denied_type = asyncio.run(run())
    assert status["brightness"] == 5
    assert denied_type == ErrorType.ACCESS_DENIED.value
    assert backend.calls == [("device_status",), ("send_static_keys", {0x42: (255, 0, 0)})]
