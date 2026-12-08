"""Try real connections from inside a simulator and report which ones the network allows.

Run it in simulator 1, giving simulator 2's address (see AWS.md):
docker exec -i quikquak-multiuser-quikquak-1-1 /app/.venv/bin/python - <simulator-2-ip> < check_network.py
"""

import socket
import sys

TIMEOUT_SECONDS = 3


def default_gateway() -> str:
    """The Docker bridge address of the host, read from the kernel routing table."""
    with open("/proc/net/route") as routes:
        for line in routes.readlines()[1:]:
            fields = line.split()
            if fields[1] == "00000000":
                return socket.inet_ntoa(bytes.fromhex(fields[2])[::-1])
    raise SystemExit("No default route.")


def attempt(host: str, port: int) -> str:
    try:
        with socket.create_connection((host, port), timeout=TIMEOUT_SECONDS):
            return "connected"
    except ConnectionRefusedError:
        return "refused (reachable, nothing listening)"
    except socket.gaierror:
        return "name not found"
    except OSError as error:
        return f"blocked ({error.__class__.__name__})"


host_address = default_gateway()
checks = [
    ("Selkies gateway, expected connected", "gateway", 8080),
    ("session manager, expected connected", "session-manager", 8000),
    ("host SSH, expected blocked on AWS", host_address, 22),
    ("instance metadata, expected blocked", "169.254.169.254", 80),
    ("internet, expected connected", "pypi.org", 443),
]
if len(sys.argv) > 1:
    other_simulator = sys.argv[1]
    checks += [
        ("other simulator's stream, expected blocked", other_simulator, 8080),
        ("other simulator's reset agent, expected blocked", other_simulator, 9000),
    ]

for label, host, port in checks:
    print(f"{label:52} {host}:{port} -> {attempt(host, port)}")
