
import hashlib
import shutil
from datetime import datetime
from pathlib import Path

from app.file_registry import load_registry, save_registry, registry_lock

UPLOAD_DIR = Path("final_knowledge_base/documents")
VERSIONS_DIR = Path("data/versions")


def calculate_file_hash(file_path: Path) -> str:
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def create_rollback_backup(current_file: Path) -> Path:
    """Preserve the expected backup name without overwriting old backups."""
    VERSIONS_DIR.mkdir(parents=True, exist_ok=True)

    # Keep compatibility with existing tests and expected filenames.
    backup = VERSIONS_DIR / f"before_rollback_{current_file.name}"

    # If that backup already exists, use a unique name instead.
    if backup.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = VERSIONS_DIR / (
            f"before_rollback_{current_file.stem}_{timestamp}"
            f"{current_file.suffix}"
        )

    shutil.copy2(current_file, backup)
    return backup



def rollback_document(filename: str, version_filename: str) -> dict:
    if Path(filename).name != filename:
        raise ValueError("Invalid filename")

    if Path(version_filename).name != version_filename:
        raise ValueError("Invalid version filename")

    current_file = UPLOAD_DIR / filename
    previous_version = VERSIONS_DIR / version_filename

    if not previous_version.is_file():
        raise FileNotFoundError("Previous version not found")

    current_file.parent.mkdir(parents=True, exist_ok=True)

    # Preserve the currently active document first.
    if current_file.is_file():
        create_rollback_backup(current_file)

    # Restore the previous version.
    shutil.copy2(previous_version, current_file)
    restored_hash = calculate_file_hash(current_file)

    # Protect the complete registry read-modify-write operation.
    with registry_lock:
        records = load_registry()
        updated = False

        for record in reversed(records):
            if (
                record.get("filename") == filename
                and record.get("status") in {
                    "uploaded", "new", "modified"
                }
            ):
                record["sha256"] = restored_hash
                record["location"] = str(current_file)
                record["status"] = "modified"
                updated = True
                break

        if not updated:
            raise RuntimeError(
                f"No active registry record found for {filename}"
            )

        save_registry(records)

    return {
        "filename": filename,
        "status": "rolled_back",
        "sha256": restored_hash,
        "message": "Previous version restored and registry updated."
    }


def deactivate_new_document(filename: str) -> dict:
    """Deactivate a newly activated document after a failed health check."""
    if Path(filename).name != filename:
        raise ValueError("Invalid filename")

    current_file = UPLOAD_DIR / filename

    # Serialize rollback operations for the same registry.
    with registry_lock:
        records = load_registry()

        active_record_index = None

        for index in range(len(records) - 1, -1, -1):
            record = records[index]

            if (
                record.get("filename") == filename
                and record.get("status") in {
                    "uploaded", "new", "modified"
                }
            ):
                active_record_index = index
                break

        if active_record_index is None:
            if not current_file.is_file():
                return {
                    "filename": filename,
                    "status": "already_inactive",
                    "message": "No active document or registry record found."
                }

            raise RuntimeError(
                f"File exists but no active registry record was found: {filename}"
            )

        # Preserve the failed document before removing it.
        if current_file.is_file():
            create_rollback_backup(current_file)
            current_file.unlink()

        records[active_record_index]["status"] = "rolled_back"
        records[active_record_index]["location"] = None
        save_registry(records)

    return {
        "filename": filename,
        "status": "rolled_back",
        "message": "New document deactivated after failed health checks."
    }
