#!/usr/bin/env bash
# Start the virtual display and the Selkies server, which runs QuikQuak as a kiosk.
# Selkies reads its kiosk settings from the SELKIES_* variables set in the Dockerfile.
# The container stops when any process started here exits.
set -euo pipefail

# These may be empty temporary filesystems in the multi-user deployment.
mkdir -p -m 700 "$XDG_RUNTIME_DIR"
mkdir -p -m 1777 /tmp/.X11-unix
mkdir -p /data/imports /data/exports

stop_children() {
    trap - EXIT
    kill $(jobs -p) 2>/dev/null || true
    wait || true
}
trap stop_children EXIT
trap 'exit 143' TERM INT

# Selkies resizes this screen to the browser window through RandR. Xvfb cannot grow past
# its initial size, so it starts at 4K and shrinks to fit. -s 0 -dpms stop idle blanking.
Xvfb "$DISPLAY" -screen 0 3840x2160x24 -s 0 -dpms \
    +extension RANDR +extension COMPOSITE +extension DAMAGE +extension XFIXES \
    +extension XTEST +extension MIT-SHM -nolisten tcp -noreset &

display_socket="/tmp/.X11-unix/X${DISPLAY#:}"
for _ in $(seq 100); do
    [ -S "$display_socket" ] && break
    sleep 0.1
done
if [ ! -S "$display_socket" ]; then
    echo "Xvfb did not start" >&2
    exit 1
fi

if [ -n "${QUIKQUAK_CONTROL_PORT:-}" ]; then
    /app/.venv/bin/python -I /usr/local/lib/quikquak/control_agent.py &
fi

# Without arguments Selkies starts a session of its own; any option attaches it to $DISPLAY.
cd /app
/opt/selkies/bin/selkies --port="$SELKIES_PORT" &

wait -n
