"""The daemon's D-Bus methods: signatures, argument checks and the polkit gate.

SpectrumService knows nothing of the bus connection: it takes the caller's
unique bus name, the member and the arguments, and returns the reply body or
raises a DBusError. Read-only methods are open to every caller; every method
that changes the lighting needs the CONTROL_ACTION polkit authorization.
Arguments are checked here, before any backend call, because the daemon runs
as root and its callers are untrusted.
"""

import asyncio
import json
from dataclasses import dataclass
from typing import Any, Callable

from dbus_fast import DBusError, ErrorType

from effects.commands import DIRECTIONS, EFFECTS
from effects.presets import PRESETS
from models.registry import UnknownModelError
from utils.backend import MAX_BRIGHTNESS, DeviceNotFoundError, SpectrumBackend
from utils.backend.sysfs import SYSFS_LEDS
from dbus_service.authorizer import Authorizer

BUS_NAME = 'io.github.lisadavinchie.LegionSpectrum1'
OBJECT_PATH = '/io/github/lisadavinchie/LegionSpectrum1'
INTERFACE = BUS_NAME
CONTROL_ACTION = f'{BUS_NAME}.control'

ERROR_DEVICE_NOT_FOUND = f'{BUS_NAME}.Error.DeviceNotFound'
ERROR_UNKNOWN_MODEL = f'{BUS_NAME}.Error.UnknownModel'

MAX_SPEED = 3
MAX_CLOCKWISE = 2
MAX_LED_VALUE = 255
MAX_KEYS = 512
MAX_GROUPS = 32
MAX_ZONE_SPECS = 8


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _check_effect(name: str, speed: int) -> None:
    _check(name in EFFECTS, f"Unknown effect: {name}")
    _check(0 <= speed <= MAX_SPEED, f"Speed must be 0-{MAX_SPEED}, got {speed}")


def _set_led(backend: SpectrumBackend, name: str, value: int) -> list:
    _check(name in SYSFS_LEDS, f"Unknown LED: {name}. Valid: {', '.join(SYSFS_LEDS)}")
    _check(value <= MAX_LED_VALUE, f"LED value must be 0-{MAX_LED_VALUE}, got {value}")
    return [backend.set_led(name, value)]


def _set_static_keys(backend: SpectrumBackend, key_colors: dict) -> list:
    _check(len(key_colors) <= MAX_KEYS, f"At most {MAX_KEYS} keys")
    return [backend.send_static_keys({code: tuple(rgb) for code, rgb in key_colors.items()})]


def _set_effect_groups(backend: SpectrumBackend, groups: list) -> list:
    _check(len(groups) <= MAX_GROUPS, f"At most {MAX_GROUPS} groups")
    _check(sum(len(codes) for *_, codes in groups) <= MAX_KEYS, f"At most {MAX_KEYS} keys")
    for name, speed, _colors, _codes in groups:
        _check_effect(name, speed)
    return [backend.send_effect_groups(
        [(name, speed, [tuple(c) for c in colors], list(codes))
         for name, speed, colors, codes in groups])]


def _apply_preset(backend: SpectrumBackend, name: str) -> list:
    _check(name in PRESETS, f"Unknown preset: {name}. Valid: {', '.join(PRESETS)}")
    return [backend.apply_preset(name)]


def _apply_zone_effects(backend: SpectrumBackend, specs: list) -> list:
    _check(0 < len(specs) <= MAX_ZONE_SPECS, f"Give 1-{MAX_ZONE_SPECS} zone specs")
    for _zone, name, _colors, speed, direction, clockwise in specs:
        _check_effect(name, speed)
        _check(direction <= max(DIRECTIONS.values()), f"Unknown direction: {direction}")
        _check(clockwise <= MAX_CLOCKWISE, f"Unknown rotation: {clockwise}")
    backend.apply_zone_effects(
        [(zone, name, [tuple(c) for c in colors], speed, direction, clockwise)
         for zone, name, colors, speed, direction, clockwise in specs])
    return []


def _set_brightness(backend: SpectrumBackend, level: int) -> list:
    _check(level <= MAX_BRIGHTNESS, f"Brightness must be 0-{MAX_BRIGHTNESS}, got {level}")
    backend.set_brightness(level)
    return []


def _set_logo(backend: SpectrumBackend, on: bool) -> list:
    backend.set_logo(on)
    return []


@dataclass(frozen=True)
class Method:
    """One D-Bus method: its arguments, reply, polkit action and implementation.

    handler(backend, *args) runs in a worker thread and returns the reply
    body as a list matching out_signature.
    """
    name: str
    in_args: tuple[tuple[str, str], ...]  # (argument name, D-Bus signature)
    out_signature: str
    action: str | None  # polkit action; None for read-only methods
    handler: Callable[..., list]

    @property
    def in_signature(self) -> str:
        """The concatenated signature of the arguments."""
        return ''.join(signature for _name, signature in self.in_args)


METHODS = {m.name: m for m in (
    Method('GetModel', (), 's', None, lambda b: [json.dumps(b.model())]),
    Method('GetSensors', (), 's', None, lambda b: [json.dumps(b.sensors())]),
    Method('GetStatus', (), 's', None, lambda b: [json.dumps(b.device_status())]),
    Method('SetLed', (('name', 's'), ('value', 'u')), 'b', CONTROL_ACTION, _set_led),
    Method('SetStaticKeys', (('key_colors', 'a{q(yyy)}'),), 'b', CONTROL_ACTION,
           _set_static_keys),
    Method('SetEffectGroups', (('groups', 'a(sua(yyy)aq)'),), 'b', CONTROL_ACTION,
           _set_effect_groups),
    Method('ApplyPreset', (('name', 's'),), 's', CONTROL_ACTION, _apply_preset),
    Method('ApplyZoneEffects', (('specs', 'a(ssa(yyy)uuu)'),), '', CONTROL_ACTION,
           _apply_zone_effects),
    Method('SetBrightness', (('level', 'u'),), '', CONTROL_ACTION, _set_brightness),
    Method('SetLogo', (('on', 'b'),), '', CONTROL_ACTION, _set_logo),
)}


class SpectrumService:  # pylint: disable=too-few-public-methods
    """Runs METHODS on a backend for callers the authorizer lets through."""

    def __init__(self, backend: SpectrumBackend, authorizer: Authorizer):
        self.backend = backend
        self.authorizer = authorizer

    async def call(self, sender: str, member: str, signature: str,
                   args: list[Any]) -> tuple[str, list]:
        """(reply signature, reply body) of one method call.

        Raises DBusError: UnknownMethod, InvalidArgs (wrong signature or a
        rejected value), AccessDenied, DeviceNotFound, UnknownModel or
        Failed (a device I/O error).
        """
        method = METHODS.get(member)
        if method is None:
            raise DBusError(ErrorType.UNKNOWN_METHOD, f"No method {member} on {INTERFACE}")
        if signature != method.in_signature:
            raise DBusError(ErrorType.INVALID_ARGS,
                            f"{member} takes '{method.in_signature}', got '{signature}'")
        if method.action and not await self.authorizer.is_authorized(sender, method.action):
            raise DBusError(ErrorType.ACCESS_DENIED, f"Not authorized for {method.action}")
        try:
            body = await asyncio.to_thread(method.handler, self.backend, *args)
        except ValueError as e:
            raise DBusError(ErrorType.INVALID_ARGS, str(e)) from e
        except DeviceNotFoundError as e:
            raise DBusError(ERROR_DEVICE_NOT_FOUND, str(e)) from e
        except UnknownModelError as e:
            raise DBusError(ERROR_UNKNOWN_MODEL, str(e)) from e
        except OSError as e:
            raise DBusError(ErrorType.FAILED, f"Device error: {e.strerror or e}") from e
        return method.out_signature, body
