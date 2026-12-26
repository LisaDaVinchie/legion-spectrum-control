"""Who may call the daemon's write methods: the Authorizer interface and polkit.

The service asks an Authorizer before every method that changes the
lighting. PolkitAuthorizer asks polkit, which decides from the action's
policy file (installed with the daemon) whether the caller is allowed,
must authenticate (polkit then shows its password dialog) or is refused.
"""

from abc import ABC, abstractmethod

from dbus_fast import Message, MessageType, Variant

POLKIT_BUS_NAME = 'org.freedesktop.PolicyKit1'
POLKIT_PATH = '/org/freedesktop/PolicyKit1/Authority'
POLKIT_INTERFACE = 'org.freedesktop.PolicyKit1.Authority'
# CheckAuthorization(subject, action_id, details, flags, cancellation_id)
CHECK_AUTHORIZATION_SIGNATURE = '(sa{sv})sa{ss}us'
ALLOW_USER_INTERACTION = 1


class Authorizer(ABC):  # pylint: disable=too-few-public-methods
    """Decides whether a bus peer may perform a polkit action."""

    @abstractmethod
    async def is_authorized(self, sender: str, action: str) -> bool:
        """True when the peer with unique bus name sender may perform action."""


class PolkitAuthorizer(Authorizer):  # pylint: disable=too-few-public-methods
    """Asks polkit over the system bus, letting it prompt for a password."""

    def __init__(self, bus):
        """bus: a connected dbus_fast.aio.MessageBus (the system bus)."""
        self.bus = bus

    async def is_authorized(self, sender: str, action: str) -> bool:
        """polkit's verdict; False when polkit refuses or cannot be asked."""
        reply = await self.bus.call(Message(
            destination=POLKIT_BUS_NAME,
            path=POLKIT_PATH,
            interface=POLKIT_INTERFACE,
            member='CheckAuthorization',
            signature=CHECK_AUTHORIZATION_SIGNATURE,
            body=[('system-bus-name', {'name': Variant('s', sender)}),
                  action, {}, ALLOW_USER_INTERACTION, ''],
        ))
        if reply.message_type != MessageType.METHOD_RETURN:
            return False
        is_authorized, _is_challenge, _details = reply.body[0]
        return bool(is_authorized)
