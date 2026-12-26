#!/usr/bin/env bash
# Install, or remove, the system files spectrum-daemon needs: the D-Bus
# policy and activation file, the polkit action and the systemd unit.
#
# Usage: sudo packaging/install.sh [--uninstall] [--no-reload]
#   VENV=<dir>     virtualenv holding bin/spectrum-daemon
#                  (default /opt/legion-spectrum-control/venv)
#   DESTDIR=<dir>  staging root for packagers and tests (default: the system)
#   --no-reload    skip `systemctl daemon-reload` and `systemctl reload dbus`
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
NAME=io.github.lisadavinchie.LegionSpectrum1
UNIT=legion-spectrum-daemon.service
VENV=${VENV:-/opt/legion-spectrum-control/venv}
DESTDIR=${DESTDIR:-}

uninstall=0
reload=1
for arg in "$@"; do
    case $arg in
        --uninstall) uninstall=1 ;;
        --no-reload) reload=0 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

BUS_POLICY=$DESTDIR/usr/share/dbus-1/system.d/$NAME.conf
ACTIVATION=$DESTDIR/usr/share/dbus-1/system-services/$NAME.service
POLKIT_ACTION=$DESTDIR/usr/share/polkit-1/actions/$NAME.policy
UNIT_FILE=$DESTDIR/etc/systemd/system/$UNIT

if (( uninstall )); then
    rm -f "$BUS_POLICY" "$ACTIVATION" "$POLKIT_ACTION" "$UNIT_FILE"
    echo "Removed the spectrum-daemon system files."
else
    if [[ ! -x $VENV/bin/spectrum-daemon ]]; then
        echo "No $VENV/bin/spectrum-daemon: run \`pip install '.[daemon]'\` in that" \
             "virtualenv first, or set VENV." >&2
        exit 1
    fi
    install -Dm644 "$HERE/dbus/$NAME.conf" "$BUS_POLICY"
    install -Dm644 "$HERE/dbus/$NAME.service" "$ACTIVATION"
    install -Dm644 "$HERE/polkit/$NAME.policy" "$POLKIT_ACTION"
    install -d "$(dirname "$UNIT_FILE")"
    sed "s|^ExecStart=.*|ExecStart=$VENV/bin/spectrum-daemon|" \
        "$HERE/systemd/$UNIT" > "$UNIT_FILE"
    chmod 644 "$UNIT_FILE"
    echo "Installed spectrum-daemon for $VENV."
fi

if (( reload )); then
    systemctl daemon-reload
    systemctl reload dbus
fi
