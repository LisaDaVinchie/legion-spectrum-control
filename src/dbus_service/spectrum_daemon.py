#!/usr/bin/env python3
"""
Privileged D-Bus service for the Spectrum lighting controller.
Run from src/ with: sudo python3 -m dbus_service.spectrum_daemon

Owns BUS_NAME on the system bus and drives the hardware in-process
(LocalBackend); polkit decides which callers may change the lighting. It
needs the D-Bus policy and polkit action files installed to be allowed to
own the name and to be reachable.
"""

import asyncio
import logging
import os
import sys

from dbus_fast import BusType
from dbus_fast.aio import MessageBus
from dbus_fast.constants import RequestNameReply

from utils.backend import LocalBackend
from dbus_service.authorizer import PolkitAuthorizer
from dbus_service.bus import MessageHandler
from dbus_service.service import BUS_NAME, SpectrumService

LOGGER = logging.getLogger('spectrum-daemon')


async def serve() -> None:
    """Own BUS_NAME on the system bus and answer calls until disconnected."""
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    service = SpectrumService(LocalBackend(), PolkitAuthorizer(bus))
    bus.add_message_handler(MessageHandler(bus, service))
    reply = await bus.request_name(BUS_NAME)
    if reply != RequestNameReply.PRIMARY_OWNER:
        bus.disconnect()
        raise SystemExit(f"Could not own {BUS_NAME}: {reply.name}")
    LOGGER.info("Serving %s", BUS_NAME)
    await bus.wait_for_disconnect()


def main():
    """Run the daemon; it must be root to reach hidraw and sysfs."""
    if os.geteuid() != 0:
        print("The daemon needs root for hidraw access. "
              "Run from src/ with: sudo python3 -m dbus_service.spectrum_daemon")
        sys.exit(1)
    logging.basicConfig(level=logging.INFO, format='%(name)s: %(message)s')
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
