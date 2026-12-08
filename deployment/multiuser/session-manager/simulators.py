"""Calls to the control agent and Selkies server inside each simulator container."""

import json
import urllib.request

CONTROL_PORT = 9000
SELKIES_PORT = 8080
TIMEOUT_SECONDS = 3


def host(slot: int) -> str:
    """Compose service name of the simulator for a slot, resolvable on that slot's own network."""
    return f"quikquak-{slot}"


def status(slot: int) -> dict | None:
    """Uptime and input idle time in seconds, or None while the simulator is unreachable."""
    try:
        with urllib.request.urlopen(f"http://{host(slot)}:{CONTROL_PORT}/status", timeout=TIMEOUT_SECONDS) as reply:
            return json.load(reply)
    except (OSError, ValueError):
        return None


def request_reset(slot: int) -> bool:
    """Ask the simulator to restart, which ends its streams and empties its temporary filesystems."""
    request = urllib.request.Request(f"http://{host(slot)}:{CONTROL_PORT}/reset", method="POST")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS):
            return True
    except OSError:
        return False


def streaming_ready(slot: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://{host(slot)}:{SELKIES_PORT}/api/health", timeout=TIMEOUT_SECONDS) as reply:
            return reply.status == 200
    except OSError:
        return False
