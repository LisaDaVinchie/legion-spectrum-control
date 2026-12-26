"""Tests for the polkit CheckAuthorization call."""

import asyncio

import pytest
from dbus_fast import Message, MessageType

from dbus_service import authorizer as auth


class FakeBus:
    """Answers bus.call() with a canned reply; records the request."""

    def __init__(self, reply):
        self.reply = reply
        self.sent = None

    async def call(self, msg):
        self.sent = msg
        return self.reply


def _polkit_reply(is_authorized):
    return Message(message_type=MessageType.METHOD_RETURN, reply_serial=1,
                   signature='(bba{ss})', body=[[is_authorized, False, {}]])


@pytest.mark.parametrize("allowed", [True, False])
def test_polkit_verdict_is_returned(allowed):
    bus = FakeBus(_polkit_reply(allowed))
    assert asyncio.run(auth.PolkitAuthorizer(bus).is_authorized(':1.7', 'x.y.control')) is allowed


def test_request_names_the_caller_and_allows_a_password_prompt():
    bus = FakeBus(_polkit_reply(True))
    asyncio.run(auth.PolkitAuthorizer(bus).is_authorized(':1.7', 'x.y.control'))
    msg = bus.sent
    assert (msg.destination, msg.path, msg.member) == (
        auth.POLKIT_BUS_NAME, auth.POLKIT_PATH, 'CheckAuthorization')
    assert msg.signature == auth.CHECK_AUTHORIZATION_SIGNATURE
    (kind, details), action, _, flags, _ = msg.body
    assert (kind, details['name'].value, action) == ('system-bus-name', ':1.7', 'x.y.control')
    assert flags == auth.ALLOW_USER_INTERACTION


def test_polkit_error_reply_denies():
    error = Message(message_type=MessageType.ERROR, reply_serial=1,
                    error_name='org.freedesktop.DBus.Error.ServiceUnknown',
                    signature='s', body=['no polkit'])
    assert asyncio.run(auth.PolkitAuthorizer(FakeBus(error)).is_authorized(':1.7', 'a.b')) is False
