"""Sign-in and simulator allocation for the multi-user deployment.

The gateway asks /_session/auth before every request and WebSocket, and routes the browser to the
simulator this service names. Sessions end on logout or inactivity, and their simulator is reset
before anyone else gets it.
"""

import hashlib
import logging
import os
import secrets
import threading
import time
from pathlib import Path

from flask import Flask, make_response, redirect, render_template, request
from werkzeug.security import check_password_hash

import simulators
from store import SlotStore

SESSIONS = int(os.environ.get("SESSIONS", "2"))
# The number of simulator services defined in docker-compose.yml.
MAX_SESSIONS = int(os.environ["MAX_SESSIONS"])
IDLE_TIMEOUT_SECONDS = 60 * float(os.environ.get("IDLE_TIMEOUT_MINUTES", "30"))
RESET_RETRY_SECONDS = 60
CHECK_INTERVAL_SECONDS = 5
ALLOWED_ORIGINS = {origin.strip() for origin in os.environ["ALLOWED_ORIGINS"].split(",") if origin.strip()}
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"
# Over HTTPS the __Host- prefix makes browsers refuse the cookie unless it is Secure, host-only and on /.
COOKIE_NAME = "__Host-quikquak_session" if COOKIE_SECURE else "quikquak_session"
PASSWORD_HASH = Path(os.environ.get("PASSWORD_HASH_FILE", "/run/secrets/password_hash")).read_text().strip()
DATABASE = os.environ.get("DATABASE", "/var/lib/session-manager/sessions.db")

if not 1 <= SESSIONS <= MAX_SESSIONS:
    raise SystemExit(f"SESSIONS must be between 1 and {MAX_SESSIONS}, the simulators defined in docker-compose.yml.")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("session-manager")
app = Flask(__name__)
store = SlotStore(DATABASE, SESSIONS)
# Sessions from before a restart or update may point at recreated simulators, or at ones still
# holding a previous user's files. End them before serving; run_checks resets their simulators.
slots_held_before_start = store.reset_all_in_use()


def token_hash(token: str) -> str:
    """Only hashes of session tokens are stored, so the database alone cannot hijack a session."""
    return hashlib.sha256(token.encode()).hexdigest()


def current_slot() -> int | None:
    token = request.cookies.get(COOKIE_NAME)
    return store.slot_for(token_hash(token)) if token else None


def origin_allowed() -> bool:
    """Browsers send Origin on WebSockets and form posts; refuse those from other sites."""
    origin = request.headers.get("Origin")
    return origin is None or origin in ALLOWED_ORIGINS


def release(slot: int, reason: str) -> None:
    store.start_reset(slot)
    simulators.request_reset(slot)
    log.info("slot %d released (%s); resetting", slot, reason)


@app.get("/_session/auth")
def authorize():
    """Subrequest from the gateway: 204 with the simulator host, 401 to sign in, 403 for a foreign origin."""
    if not origin_allowed():
        return "", 403
    slot = current_slot()
    if slot is None:
        return "", 401
    response = make_response("", 204)
    response.headers["X-Simulator"] = simulators.host(slot)
    return response


def render_login(error: str | None = None) -> str:
    return render_template("login.html", error=error, active=len(store.assigned()), total=SESSIONS)


@app.get("/_session/login")
def login_form():
    if current_slot() is not None:
        return redirect("/")
    return render_login()


@app.post("/_session/login")
def login():
    if not origin_allowed():
        return "", 403
    if current_slot() is not None:
        return redirect("/", code=303)
    if not check_password_hash(PASSWORD_HASH, request.form.get("password", "")):
        time.sleep(1)
        return render_login("Wrong password."), 401

    token = secrets.token_urlsafe(32)
    slot = store.assign(token_hash(token))
    if slot is None:
        message = f"All {SESSIONS} simulators are in use. Try again in a few minutes."
        return render_template("message.html", title="QuikQuak is full", message=message), 503

    log.info("slot %d assigned", slot)
    response = redirect("/", code=303)
    response.set_cookie(COOKIE_NAME, token, httponly=True, samesite="Lax", secure=COOKIE_SECURE, path="/")
    return response


@app.get("/_session/logout")
def logout_form():
    return render_template("logout.html")


@app.post("/_session/logout")
def logout():
    if not origin_allowed():
        return "", 403
    slot = current_slot()
    if slot is not None:
        release(slot, "logout")
    response = make_response(render_template("message.html", title="Signed out", message="Your simulator was reset."))
    response.delete_cookie(COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=True, samesite="Lax")
    return response


def check_slots() -> None:
    """Expire idle sessions, and free slots whose simulator has restarted and is streaming again."""
    now = time.time()
    for slot, assigned_at in store.assigned():
        status = simulators.status(slot)
        if status is None:
            continue
        idle_seconds = min(status["idle_seconds"], now - assigned_at)
        if idle_seconds > IDLE_TIMEOUT_SECONDS:
            release(slot, f"idle for {idle_seconds / 60:.0f} minutes")

    for slot, requested_at in store.resetting():
        status = simulators.status(slot)
        restarted = status is not None and status["uptime_seconds"] < now - requested_at
        if restarted and simulators.streaming_ready(slot):
            store.finish_reset(slot)
            log.info("slot %d reset and free", slot)
        elif now - requested_at > RESET_RETRY_SECONDS:
            store.start_reset(slot)
            simulators.request_reset(slot)
            log.warning("slot %d reset retried", slot)


def run_checks() -> None:
    for slot in slots_held_before_start:
        simulators.request_reset(slot)
        log.info("slot %d was in use before this start; resetting", slot)
    while True:
        try:
            check_slots()
        except Exception:
            log.exception("slot check failed")
        time.sleep(CHECK_INTERVAL_SECONDS)


threading.Thread(target=run_checks, name="slot-checks", daemon=True).start()
