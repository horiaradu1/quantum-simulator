"""SQLite record of which browser session holds which simulator slot."""

import sqlite3
import time
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS slots (
    slot INTEGER PRIMARY KEY,
    state TEXT NOT NULL CHECK (state IN ('free', 'assigned', 'resetting')),
    session_hash TEXT UNIQUE,
    assigned_at REAL,
    reset_requested_at REAL
)
"""


class SlotStore:
    """Assigns free simulator slots to sessions atomically and tracks slots being reset."""

    def __init__(self, path: str, slot_count: int):
        self._path = path
        with self._connect() as db:
            db.execute(SCHEMA)
            # A smaller pool ends sessions on removed simulators; their containers no longer run.
            db.execute("DELETE FROM slots WHERE slot > ?", (slot_count,))
            db.executemany(
                "INSERT OR IGNORE INTO slots (slot, state) VALUES (?, 'free')",
                [(slot,) for slot in range(1, slot_count + 1)],
            )

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self._path, timeout=10, isolation_level=None)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            yield db
        finally:
            db.close()

    def assign(self, session_hash: str) -> int | None:
        """Give the lowest free slot to the session in one statement, or None when all are taken."""
        with self._connect() as db:
            row = db.execute(
                """
                UPDATE slots
                SET state = 'assigned', session_hash = ?, assigned_at = ?
                WHERE slot = (SELECT slot FROM slots WHERE state = 'free' ORDER BY slot LIMIT 1)
                RETURNING slot
                """,
                (session_hash, time.time()),
            ).fetchone()
        return row[0] if row else None

    def slot_for(self, session_hash: str) -> int | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT slot FROM slots WHERE session_hash = ? AND state = 'assigned'", (session_hash,)
            ).fetchone()
        return row[0] if row else None

    def start_reset(self, slot: int) -> None:
        """Detach the slot from its session so it cannot be assigned until the reset finishes."""
        with self._connect() as db:
            db.execute(
                """
                UPDATE slots SET state = 'resetting', session_hash = NULL, assigned_at = NULL,
                                 reset_requested_at = ?
                WHERE slot = ?
                """,
                (time.time(), slot),
            )

    def reset_all_in_use(self) -> list[int]:
        """Detach every assigned or resetting slot from its session and restart its reset clock."""
        with self._connect() as db:
            rows = db.execute(
                """
                UPDATE slots SET state = 'resetting', session_hash = NULL, assigned_at = NULL,
                                 reset_requested_at = ?
                WHERE state IN ('assigned', 'resetting')
                RETURNING slot
                """,
                (time.time(),),
            ).fetchall()
        return sorted(slot for (slot,) in rows)

    def finish_reset(self, slot: int) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE slots SET state = 'free', reset_requested_at = NULL WHERE slot = ? AND state = 'resetting'",
                (slot,),
            )

    def assigned(self) -> list[tuple[int, float]]:
        with self._connect() as db:
            return db.execute("SELECT slot, assigned_at FROM slots WHERE state = 'assigned'").fetchall()

    def resetting(self) -> list[tuple[int, float]]:
        with self._connect() as db:
            return db.execute("SELECT slot, reset_requested_at FROM slots WHERE state = 'resetting'").fetchall()
