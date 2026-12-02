
import os
import time
from pathlib import Path

from app.retention import cleanup_expired_uploads


def test_expired_file_is_deleted(tmp_path: Path):
    old_file = tmp_path / "expired.pdf"
    old_file.write_bytes(b"test file")

    # Make the file two hours old.
    old_time = time.time() - (2 * 60 * 60)
    os.utime(old_file, (old_time, old_time))

    deleted = cleanup_expired_uploads(
        upload_dir=tmp_path,
        retention_hours=1,
    )

    assert deleted == 1
    assert not old_file.exists()


def test_recent_file_is_kept(tmp_path: Path):
    recent_file = tmp_path / "recent.pdf"
    recent_file.write_bytes(b"test file")

    deleted = cleanup_expired_uploads(
        upload_dir=tmp_path,
        retention_hours=24,
    )

    assert deleted == 0
    assert recent_file.exists()


def test_missing_directory_is_safe(tmp_path: Path):
    missing_dir = tmp_path / "does_not_exist"

    deleted = cleanup_expired_uploads(
        upload_dir=missing_dir,
        retention_hours=24,
    )

    assert deleted == 0

def test_protected_expired_file_is_kept(tmp_path: Path):
    protected_file = tmp_path / "currently_processing.pdf"
    protected_file.write_bytes(b"test file")

    # Make the file two hours old so it is expired.
    old_time = time.time() - (2 * 60 * 60)
    os.utime(protected_file, (old_time, old_time))

    deleted = cleanup_expired_uploads(
        upload_dir=tmp_path,
        retention_hours=1,
        protected_paths={protected_file},
    )

    assert deleted == 0
    assert protected_file.exists()

def test_retention_hours_can_be_configured_with_environment_variable(
    monkeypatch,
):
    import importlib
    import app.retention as retention

    monkeypatch.setenv("UPLOAD_RETENTION_HOURS", "2")

    reloaded_retention = importlib.reload(retention)

    assert reloaded_retention.UPLOAD_RETENTION_HOURS == 2.0

    # Restore the module's default configuration after the test.
    monkeypatch.delenv("UPLOAD_RETENTION_HOURS", raising=False)
    importlib.reload(retention)
