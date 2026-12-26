"""Fixtures for the D-Bus tests: a private bus and the daemon's service on it."""

import asyncio
import shutil
import subprocess
import threading

import pytest
from dbus_fast.aio import MessageBus
from dbus_fast.constants import RequestNameReply

from dbus_service.authorizer import Authorizer
from dbus_service.bus import MessageHandler
from dbus_service.service import BUS_NAME, SpectrumService


class AllowIf(Authorizer):  # pylint: disable=too-few-public-methods
    """Allows while .allow is true."""

    def __init__(self):
        self.allow = True

    async def is_authorized(self, sender, action):
        return self.allow


@pytest.fixture(name="authorizer")
def fixture_authorizer():
    """An authorizer that allows until told otherwise."""
    return AllowIf()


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


@pytest.fixture(name="daemon")
def fixture_daemon(bus_address, backend, authorizer):
    """The daemon's service on the private bus, served from its own thread.

    Yields the bus address; the service drives the FakeBackend.
    """
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()

    async def start():
        bus = await MessageBus(bus_address=bus_address).connect()
        bus.add_message_handler(MessageHandler(bus, SpectrumService(backend, authorizer)))
        assert await bus.request_name(BUS_NAME) == RequestNameReply.PRIMARY_OWNER
        return bus

    bus = asyncio.run_coroutine_threadsafe(start(), loop).result(5)
    yield bus_address
    loop.call_soon_threadsafe(bus.disconnect)
    loop.call_soon_threadsafe(loop.stop)
    thread.join()
    loop.close()
