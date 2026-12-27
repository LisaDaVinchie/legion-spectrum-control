"""SpectrumBackend that asks spectrum-daemon over D-Bus (no root needed).

The web server is synchronous, while dbus-fast is asyncio-based, so the
client runs its own event loop in a daemon thread and blocks on each call.
Daemon errors are turned back into the exceptions SpectrumBackend promises,
so the web handler treats both backends alike.
"""

import asyncio
import json
import threading

from dbus_fast import BusType, Message, MessageType
from dbus_fast.aio import MessageBus
from dbus_fast.constants import ErrorType

from models.registry import UnknownModelError
from utils.backend import RGB, DeviceNotFoundError, EffectGroup, SpectrumBackend, ZoneSpec
from dbus_service.service import (
    BUS_NAME, ERROR_DEVICE_NOT_FOUND, ERROR_UNKNOWN_MODEL, INTERFACE, OBJECT_PATH,
)

# Long enough for a polkit password dialog (inactive or remote sessions).
CALL_TIMEOUT_S = 120
NOT_RUNNING = (ErrorType.SERVICE_UNKNOWN.value, ErrorType.NAME_HAS_NO_OWNER.value,
               'org.freedesktop.systemd1.NoSuchUnit')


def error_from_reply(name: str, text: str) -> Exception:
    """The SpectrumBackend exception for a D-Bus error the daemon replied with."""
    if name == ErrorType.INVALID_ARGS.value:
        return ValueError(text)
    if name == ErrorType.ACCESS_DENIED.value:
        return PermissionError(f"Not allowed to change the lighting: {text}")
    if name == ERROR_DEVICE_NOT_FOUND:
        return DeviceNotFoundError()
    if name == ERROR_UNKNOWN_MODEL:
        return UnknownModelError.from_message(text)
    if name in NOT_RUNNING:
        return OSError(f"spectrum-daemon is not available ({text}); "
                       "reinstall the legion-spectrum-control package or, for a manual "
                       "install, run packaging/install.sh")
    return OSError(f"{name}: {text}")


class DBusBackend(SpectrumBackend):
    """Calls spectrum-daemon; safe to share between threads."""

    def __init__(self, bus_address: str | None = None, timeout: float = CALL_TIMEOUT_S):
        """Connect to the system bus, or to bus_address (tests)."""
        self.timeout = timeout
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever,
                                        name='spectrum-dbus', daemon=True)
        self._thread.start()
        try:
            self._bus = self._run(self._connect(bus_address))
        except BaseException:
            self._stop_loop()
            raise

    @staticmethod
    async def _connect(bus_address: str | None) -> MessageBus:
        # Built inside the client's loop: a MessageBus binds to the running loop.
        bus = MessageBus(bus_address=bus_address) if bus_address else \
            MessageBus(bus_type=BusType.SYSTEM)
        return await bus.connect()

    def _run(self, coroutine):
        return asyncio.run_coroutine_threadsafe(coroutine, self._loop).result(self.timeout)

    def _stop_loop(self):
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join()
        self._loop.close()

    def close(self) -> None:
        """Disconnect and stop the client's event loop; call it once."""
        self._loop.call_soon_threadsafe(self._bus.disconnect)
        self._stop_loop()

    def _call(self, member: str, signature: str, *args) -> list:
        reply = self._run(self._bus.call(Message(
            destination=BUS_NAME, path=OBJECT_PATH, interface=INTERFACE,
            member=member, signature=signature, body=list(args))))
        if reply.message_type == MessageType.ERROR:
            raise error_from_reply(reply.error_name, reply.body[0] if reply.body else '')
        return reply.body

    def model(self) -> dict:
        return json.loads(self._call('GetModel', '')[0])

    def sensors(self) -> dict:
        return json.loads(self._call('GetSensors', '')[0])

    def device_status(self) -> dict:
        return json.loads(self._call('GetStatus', '')[0])

    def set_led(self, name: str, value: int) -> bool:
        return self._call('SetLed', 'su', name, value)[0]

    def send_static_keys(self, key_colors: dict[int, RGB]) -> bool:
        return self._call('SetStaticKeys', 'a{q(yyy)}', dict(key_colors))[0]

    def send_effect_groups(self, groups: list[EffectGroup]) -> bool:
        return self._call('SetEffectGroups', 'a(sua(yyy)aq)',
                          [list(group) for group in groups])[0]

    def apply_preset(self, name: str) -> str:
        return self._call('ApplyPreset', 's', name)[0]

    def apply_zone_effects(self, specs: list[ZoneSpec]) -> None:
        self._call('ApplyZoneEffects', 'a(ssa(yyy)uuu)', [list(spec) for spec in specs])

    def set_brightness(self, level: int) -> None:
        self._call('SetBrightness', 'u', level)

    def set_logo(self, on: bool) -> None:
        self._call('SetLogo', 'b', on)
