
import json
import sqlite3
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import (
    SESSION_INACTIVITY_MINUTES,
    SESSION_RESTORE_HOURS,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE = PROJECT_DIR / "data" / "session_store.db"


class SessionManager:
    """
    Persistent session management using SQLite.

    Each conversation is isolated by customer_id and client_id.
    """

    def __init__(
        self,
        database_path=None,
        inactivity_minutes=None,
        restore_hours=None,
    ):
        self.database_path = Path(
            database_path or DEFAULT_DATABASE
        )

        self.inactivity_minutes = (
            inactivity_minutes
            if inactivity_minutes is not None
            else SESSION_INACTIVITY_MINUTES
        )

        self.restore_hours = (
            restore_hours
            if restore_hours is not None
            else SESSION_RESTORE_HOURS
        )

        if self.inactivity_minutes <= 0 or self.restore_hours <= 0:
            raise ValueError("Session timings must be positive.")

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    # -----------------------------------------------------
    # DATABASE
    # -----------------------------------------------------

    def _connect(self):
        connection = sqlite3.connect(
            str(self.database_path),
            timeout=10,
        )

        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self):
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    client_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    last_activity_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary_json TEXT
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_sessions_customer_client
                ON sessions(customer_id, client_id, created_at)
                """
            )

    # -----------------------------------------------------
    # TIME HELPERS
    # -----------------------------------------------------

    @staticmethod
    def _current_time(now=None):
        if now is None:
            return datetime.now(timezone.utc)

        if now.tzinfo is None:
            return now.replace(tzinfo=timezone.utc)

        return now.astimezone(timezone.utc)

    @staticmethod
    def _parse_time(value):
        return datetime.fromisoformat(value)

    # -----------------------------------------------------
    # SESSION CREATION AND RESTORATION
    # -----------------------------------------------------

    def get_or_create_session(
        self,
        customer_id,
        client_id,
        now=None,
    ):
        """
        Return the active session, restore a recent session,
        or create a completely new session.

        client_id distinguishes simultaneous conversations
        belonging to the same customer.
        """

        if not customer_id or not client_id:
            raise ValueError(
                "Both customer_id and client_id are required."
            )

        current_time = self._current_time(now)
        current_timestamp = current_time.isoformat()

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")

            previous = connection.execute(
                """
                SELECT *
                FROM sessions
                WHERE customer_id = ?
                  AND client_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (customer_id, client_id),
            ).fetchone()

            previous_summary = None
            status = "created"

            if previous:
                last_activity = self._parse_time(
                    previous["last_activity_at"]
                )

                inactive_for = current_time - last_activity

                # Existing session is still active.
                if (
                    inactive_for
                    < timedelta(minutes=self.inactivity_minutes)
                    and previous["status"] == "active"
                ):
                    connection.execute(
                        """
                        UPDATE sessions
                        SET last_activity_at = ?
                        WHERE session_id = ?
                        """,
                        (
                            current_timestamp,
                            previous["session_id"],
                        ),
                    )

                    return {
                        "session_id": previous["session_id"],
                        "status": "active",
                        "restored": False,
                        "summary": json.loads(
                            previous["summary_json"]
                        ) if previous["summary_json"] else None,
                    }

                # Mark the previous session as inactive.
                connection.execute(
                    """
                    UPDATE sessions
                    SET status = 'expired'
                    WHERE session_id = ?
                    """,
                    (previous["session_id"],),
                )

                # Restore only if the return is within 24 hours.
                if (
                    inactive_for < timedelta(hours=self.restore_hours)
                    and previous["summary_json"]
                ):
                    previous_summary = json.loads(
                        previous["summary_json"]
                    )
                    status = "resumed"

            # Start a new session.
            session_id = str(uuid.uuid4())

            summary_json = (
                json.dumps(previous_summary, ensure_ascii=False)
                if previous_summary is not None
                else None
            )

            connection.execute(
                """
                INSERT INTO sessions (
                    session_id,
                    customer_id,
                    client_id,
                    created_at,
                    last_activity_at,
                    status,
                    summary_json
                )
                VALUES (?, ?, ?, ?, ?, 'active', ?)
                """,
                (
                    session_id,
                    customer_id,
                    client_id,
                    current_timestamp,
                    current_timestamp,
                    summary_json,
                ),
            )

            return {
                "session_id": session_id,
                "status": status,
                "restored": status == "resumed",
                "summary": previous_summary,
            }

    # -----------------------------------------------------
    # ACTIVITY TRACKING
    # -----------------------------------------------------

    def touch_session(
        self,
        session_id,
        now=None,
    ):
        """Update the last activity time of an active session."""

        current_timestamp = self._current_time(now).isoformat()

        with self._connect() as connection:
            result = connection.execute(
                """
                UPDATE sessions
                SET last_activity_at = ?
                WHERE session_id = ?
                  AND status = 'active'
                """,
                (current_timestamp, session_id),
            )

            return result.rowcount == 1

    # -----------------------------------------------------
    # SUMMARY PERSISTENCE
    # -----------------------------------------------------

    def save_summary(self, session_id, summary):
        """Save a conversation summary for later restoration."""

        if not isinstance(summary, dict):
            raise ValueError("Summary must be a dictionary.")

        summary_json = json.dumps(
            summary,
            ensure_ascii=False,
        )

        with self._connect() as connection:
            result = connection.execute(
                """
                UPDATE sessions
                SET summary_json = ?
                WHERE session_id = ?
                  AND status = 'active'
                """,
                (summary_json, session_id),
            )

            return result.rowcount == 1

    # -----------------------------------------------------
    # SESSION LOOKUP
    # -----------------------------------------------------

    def get_session(self, session_id):
        """Retrieve a session using its unique ID."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM sessions
                WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()

        if not row:
            return None

        return {
            "session_id": row["session_id"],
            "customer_id": row["customer_id"],
            "client_id": row["client_id"],
            "created_at": row["created_at"],
            "last_activity_at": row["last_activity_at"],
            "status": row["status"],
            "summary": (
                json.loads(row["summary_json"])
                if row["summary_json"]
                else None
            ),
        }
