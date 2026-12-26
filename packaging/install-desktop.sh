#!/usr/bin/env bash
# Install, or remove, the desktop launcher and icon for the current user
# (no sudo): the app then appears in the application grid.
#
# Usage: packaging/install-desktop.sh [--uninstall]
#   VENV=<dir>            virtualenv holding bin/spectrum-desktop
#                         (default /opt/legion-spectrum-control/venv)
#   XDG_DATA_HOME=<dir>   where launchers and icons go (default ~/.local/share)
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
APP_ID=io.github.lisadavinchie.LegionSpectrum
VENV=${VENV:-/opt/legion-spectrum-control/venv}
DATA=${XDG_DATA_HOME:-$HOME/.local/share}

uninstall=0
for arg in "$@"; do
    case $arg in
        --uninstall) uninstall=1 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

LAUNCHER=$DATA/applications/$APP_ID.desktop
ICON=$DATA/icons/hicolor/scalable/apps/$APP_ID.svg

if (( uninstall )); then
    rm -f "$LAUNCHER" "$ICON"
    echo "Removed the desktop launcher."
else
    if [[ ! -x $VENV/bin/spectrum-desktop ]]; then
        echo "No $VENV/bin/spectrum-desktop: run \`pip install '.[desktop]'\` in that" \
             "virtualenv first, or set VENV." >&2
        exit 1
    fi
    install -Dm644 "$HERE/desktop/$APP_ID.svg" "$ICON"
    install -d "$(dirname "$LAUNCHER")"
    sed "s|^Exec=.*|Exec=$VENV/bin/spectrum-desktop|" \
        "$HERE/desktop/$APP_ID.desktop" > "$LAUNCHER"
    chmod 644 "$LAUNCHER"
    echo "Installed the desktop launcher for $VENV."
fi

if command -v update-desktop-database > /dev/null; then
    update-desktop-database -q "$DATA/applications" || true
fi
