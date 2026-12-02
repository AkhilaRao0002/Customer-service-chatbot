
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

UPLOAD_DIR = Path("data/uploads")
UPLOAD_RETENTION_HOURS = float(
    os.getenv("UPLOAD_RETENTION_HOURS", "24")
)


def cleanup_expired_uploads(
    upload_dir: Path = UPLOAD_DIR,
    retention_hours: float = UPLOAD_RETENTION_HOURS,
    now: datetime | None = None,
    protected_paths: set[Path] | None = None,
) -> int:
    """Delete expired files, excluding files currently in use."""
    if retention_hours < 0:
        raise ValueError("Retention hours cannot be negative.")

    if now is None:
        now = datetime.now(timezone.utc)

    cutoff_time = (
        now.timestamp()
        - timedelta(hours=retention_hours).total_seconds()
    )

    if not upload_dir.exists():
        return 0

    protected = {
        Path(path).resolve()
        for path in (protected_paths or set())
    }

    deleted_count = 0

    for path in upload_dir.iterdir():
        if not path.is_file():
            continue

        # Never delete a file that an active job is using.
        if path.resolve() in protected:
            continue

        try:
            if path.stat().st_mtime <= cutoff_time:
                path.unlink()
                deleted_count += 1
        except OSError:
            logger.warning("Could not remove an expired upload.")

    return deleted_count
