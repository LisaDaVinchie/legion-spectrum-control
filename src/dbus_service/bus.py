"""Glue between a dbus-fast bus connection and SpectrumService.

dbus-fast's ServiceInterface does not tell a method who called it, and the
polkit check needs the caller's unique bus name. So the daemon installs a
message handler (MessageBus.add_message_handler, public dbus-fast API) that
takes every method call on OBJECT_PATH, runs it through the service in a
task and sends the reply or the error itself. Introspection XML is built
from the same METHODS table, so clients and busctl see the real API.
"""

import asyncio

from dbus_fast import DBusError, Message, MessageType
from dbus_fast.constants import ErrorType, MessageFlag
from dbus_fast import introspection as intr

from dbus_service.service import INTERFACE, METHODS, OBJECT_PATH, SpectrumService

INTROSPECTABLE = 'org.freedesktop.DBus.Introspectable'


def introspection_xml() -> str:
    """Introspection document of OBJECT_PATH, with the standard interfaces."""
    node = intr.Node.default()
    node.interfaces.append(intr.Interface(INTERFACE, methods=[
        intr.Method(
            method.name,
            in_args=[intr.Arg(sig, intr.ArgDirection.IN, name) for name, sig in method.in_args],
            out_args=[intr.Arg(method.out_signature, intr.ArgDirection.OUT)]
            if method.out_signature else [],
        )
        for method in METHODS.values()
    ]))
    return node.tostring()


class MessageHandler:  # pylint: disable=too-few-public-methods
    """bus.add_message_handler() callable answering calls on OBJECT_PATH."""

    def __init__(self, bus, service: SpectrumService):
        self.bus = bus
        self.service = service
        self._tasks: set[asyncio.Task] = set()
        self._xml = introspection_xml()

    def __call__(self, msg: Message):
        """A reply Message, True when a task will reply, or None (not ours)."""
        if msg.message_type != MessageType.METHOD_CALL or msg.path != OBJECT_PATH:
            return None
        if msg.interface == INTROSPECTABLE and msg.member == 'Introspect':
            return Message.new_method_return(msg, 's', [self._xml])
        if msg.interface not in (INTERFACE, None):
            return None
        task = asyncio.ensure_future(self._reply(msg))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return True

    async def _reply(self, msg: Message) -> None:
        try:
            signature, body = await self.service.call(
                msg.sender, msg.member, msg.signature, list(msg.body))
            reply = Message.new_method_return(msg, signature, body)
        except DBusError as e:
            reply = Message.new_error(msg, e.type, e.text)
        except Exception as e:  # pylint: disable=broad-exception-caught
            # The caller gets the error type only: a traceback would disclose
            # paths and internals to any peer on the system bus.
            reply = Message.new_error(msg, ErrorType.FAILED,
                                      f"Internal error: {type(e).__name__}")
        if not msg.flags & MessageFlag.NO_REPLY_EXPECTED:
            self.bus.send(reply)
