
from datetime import datetime, timedelta, timezone

import pytest

from src.session_manager import SessionManager


@pytest.fixture
def manager(tmp_path):
    return SessionManager(
        database_path=tmp_path / "test_sessions.db"
    )


def test_create_new_session(manager):
    result = manager.get_or_create_session(
        "customer_1",
        "browser_1",
    )

    assert result["status"] == "created"
    assert result["restored"] is False
    assert result["session_id"]


def test_reuse_session_within_30_minutes(manager):
    start = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)

    first = manager.get_or_create_session(
        "customer_1", "browser_1", now=start
    )

    second = manager.get_or_create_session(
        "customer_1",
        "browser_1",
        now=start + timedelta(minutes=20),
    )

    assert first["session_id"] == second["session_id"]
    assert second["status"] == "active"


def test_session_expires_after_30_minutes(manager):
    start = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)

    first = manager.get_or_create_session(
        "customer_1", "browser_1", now=start
    )

    second = manager.get_or_create_session(
        "customer_1",
        "browser_1",
        now=start + timedelta(minutes=31),
    )

    assert first["session_id"] != second["session_id"]
    assert second["status"] == "created"


def test_restore_summary_within_24_hours(manager):
    start = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)

    first = manager.get_or_create_session(
        "customer_1", "browser_1", now=start
    )

    summary = {
        "last_topic": "refund",
        "order_id": "ORD-12345",
    }

    manager.save_summary(first["session_id"], summary)

    second = manager.get_or_create_session(
        "customer_1",
        "browser_1",
        now=start + timedelta(hours=2),
    )

    assert second["status"] == "resumed"
    assert second["restored"] is True
    assert second["summary"] == summary
    assert first["session_id"] != second["session_id"]


def test_start_fresh_after_24_hours(manager):
    start = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)

    first = manager.get_or_create_session(
        "customer_1", "browser_1", now=start
    )

    manager.save_summary(
        first["session_id"],
        {"last_topic": "refund"},
    )

    second = manager.get_or_create_session(
        "customer_1",
        "browser_1",
        now=start + timedelta(hours=25),
    )

    assert second["status"] == "created"
    assert second["restored"] is False
    assert second["summary"] is None


def test_simultaneous_clients_are_isolated(manager):
    first = manager.get_or_create_session(
        "customer_1", "browser_1"
    )

    second = manager.get_or_create_session(
        "customer_1", "browser_2"
    )

    assert first["session_id"] != second["session_id"]


def test_different_customers_are_isolated(manager):
    first = manager.get_or_create_session(
        "customer_1", "browser_1"
    )

    second = manager.get_or_create_session(
        "customer_2", "browser_1"
    )

    assert first["session_id"] != second["session_id"]


def test_save_and_retrieve_summary(manager):
    session = manager.get_or_create_session(
        "customer_1", "browser_1"
    )

    summary = {"topic": "course enrollment"}

    assert manager.save_summary(
        session["session_id"], summary
    )

    stored = manager.get_session(session["session_id"])

    assert stored["summary"] == summary


def test_touch_session(manager):
    start = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)

    session = manager.get_or_create_session(
        "customer_1", "browser_1", now=start
    )

    later = start + timedelta(minutes=20)

    assert manager.touch_session(
        session["session_id"], now=later
    )

    stored = manager.get_session(session["session_id"])

    assert stored["last_activity_at"] == later.isoformat()


def test_missing_customer_or_client_id(manager):
    with pytest.raises(ValueError):
        manager.get_or_create_session("", "browser_1")

    with pytest.raises(ValueError):
        manager.get_or_create_session("customer_1", "")


def test_session_database_persists_after_reopening(tmp_path):
    database = tmp_path / "persistent.db"

    first_manager = SessionManager(database_path=database)

    session = first_manager.get_or_create_session(
        "customer_1", "browser_1"
    )

    first_manager.save_summary(
        session["session_id"],
        {"topic": "payment"},
    )

    second_manager = SessionManager(database_path=database)

    stored = second_manager.get_session(session["session_id"])

    assert stored is not None
    assert stored["summary"] == {"topic": "payment"}
