"""Session control for the multi-user deployment: report input idle time and reset on request.

Runs inside a simulator container only when QUIKQUAK_CONTROL_PORT is set. The port is reachable
from the gateway and session manager, never from other simulators or the host.
"""

import ctypes
import json
import os
import signal
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STARTED = time.monotonic()


class XScreenSaverInfo(ctypes.Structure):
    """The XScreenSaverInfo struct from libXss, whose idle field counts milliseconds since input."""

    _fields_ = [
        ("window", ctypes.c_ulong),
        ("state", ctypes.c_int),
        ("kind", ctypes.c_int),
        ("til_or_since", ctypes.c_ulong),
        ("idle", ctypes.c_ulong),
        ("event_mask", ctypes.c_ulong),
    ]


xlib = ctypes.CDLL("libX11.so.6")
xlib.XOpenDisplay.restype = ctypes.c_void_p
xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
xlib.XDefaultRootWindow.restype = ctypes.c_ulong
xlib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
xlib.XCloseDisplay.argtypes = [ctypes.c_void_p]
xlib.XFree.argtypes = [ctypes.c_void_p]

xss = ctypes.CDLL("libXss.so.1")
xss.XScreenSaverAllocInfo.restype = ctypes.POINTER(XScreenSaverInfo)
xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(XScreenSaverInfo)]


def uptime_seconds() -> float:
    return time.monotonic() - STARTED


def input_idle_seconds() -> float:
    """Seconds since the last keyboard or mouse event, or since startup while the display is unavailable."""
    display = xlib.XOpenDisplay(None)
    if not display:
        return uptime_seconds()
    info = xss.XScreenSaverAllocInfo()
    try:
        if not xss.XScreenSaverQueryInfo(display, xlib.XDefaultRootWindow(display), info):
            return uptime_seconds()
        return info.contents.idle / 1000
    finally:
        xlib.XFree(info)
        xlib.XCloseDisplay(display)


def stop_container() -> None:
    """Stop PID 1 so Docker restarts the container with fresh temporary filesystems."""
    os.kill(1, signal.SIGTERM)


class ControlHandler(BaseHTTPRequestHandler):
    """Serves GET /status and POST /reset; every other request is refused."""

    def do_GET(self) -> None:
        if self.path != "/status":
            self.send_error(404)
            return
        status = {"uptime_seconds": uptime_seconds(), "idle_seconds": input_idle_seconds()}
        self._send_json(200, status)

    def do_POST(self) -> None:
        if self.path != "/reset":
            self.send_error(404)
            return
        self._send_json(202, {"resetting": True})
        threading.Timer(0.2, stop_container).start()

    def _send_json(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args) -> None:
        if args and str(args[1]) != "200":
            super().log_message(format, *args)


if __name__ == "__main__":
    port = int(os.environ["QUIKQUAK_CONTROL_PORT"])
    ThreadingHTTPServer(("0.0.0.0", port), ControlHandler).serve_forever()
