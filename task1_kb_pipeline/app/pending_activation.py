
import shutil
from pathlib import Path
from datetime import datetime

from app.pending_updates import load_pending_updates, PENDING_FILE
from app.file_registry import load_registry, save_registry
from app.scheduler import is_maintenance_window
import hashlib
import json

UPLOAD_DIR = Path("final_knowledge_base/documents")
VERSIONS_DIR = Path("data/versions")


def calculate_file_hash(file_path: Path) -> str:
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()

def activate_pending_updates() -> dict:
    if not is_maintenance_window():
        return {
            "status": "blocked",
            "message": "Cannot activate updates outside the maintenance window."
        }

    pending = load_pending_updates()

    if not pending:
        return {
            "status": "success",
            "message": "No pending updates to activate.",
            "activated": 0
        }

    records = load_registry()
    original_records = list(records)
    remaining = []
    activated = 0
    activation_backups = {}
    activated_versions = []
    candidates_to_delete = []

    for item in pending:
        filename = item["filename"]
        candidate_path = Path(item["candidate_path"])

        try:

            if not candidate_path.is_file():
                print(f"Candidate not found: {candidate_path}")
                remaining.append(item)
                continue

            actual_hash = calculate_file_hash(candidate_path)

            if actual_hash.lower() != item["sha256"].lower():
                print(f"Hash mismatch for {filename}. Activation rejected.")
                remaining.append(item)
                continue


            current_file = UPLOAD_DIR / filename

            # Skip activation if the production file already has
            # exactly the same content as the approved candidate.
            if (
                current_file.is_file()
                and calculate_file_hash(current_file).lower()
                == actual_hash.lower()
            ):
                print(
                    f"Skipping {filename}: production content "
                    "already matches the candidate."
                )
                candidates_to_delete.append(candidate_path)
                continue

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

            # Preserve the existing version before replacing it.
            version_path = None

            if current_file.is_file():
                VERSIONS_DIR.mkdir(parents=True, exist_ok=True)

                version_path = VERSIONS_DIR / (
                    f"{current_file.stem}_{timestamp}{current_file.suffix}"
                )
                shutil.copy2(current_file, version_path)


            # Activate the approved candidate safely.
            current_file.parent.mkdir(parents=True, exist_ok=True)

            temporary_file = current_file.with_name(
                f"{current_file.stem}_activating_{timestamp}{current_file.suffix}"
            )

            try:
                shutil.copy2(candidate_path, temporary_file)

                # Verify the temporary copy before replacing the active file.
                if calculate_file_hash(temporary_file).lower() != item["sha256"].lower():
                    raise ValueError("Candidate hash mismatch after copying.")

                # Remember the previous content so it can be restored if registry saving fails.
                if current_file.is_file():
                    activation_backups[filename] = current_file.read_bytes()
                else:
                    activation_backups[filename] = None
                # Atomic replacement on the same filesystem.
                temporary_file.replace(current_file)

            except Exception:
                temporary_file.unlink(missing_ok=True)
                raise


            # Record the newly activated version.
            records.append({
                "filename": filename,
                "sha256": item["sha256"],
                "status": item["document_status"],
                "location": str(current_file),
                "uploaded_at": datetime.now().isoformat()
            })

            # Keep the candidate until the registry and pending list are saved.
            candidates_to_delete.append(candidate_path)
            activated += 1

            activated_versions.append({
            "filename": filename,
            "previous_version": version_path.name if version_path else None
        })

        except Exception as error:
            print(f"Could not activate {filename}: {error}")
            remaining.append(item)


    try:
        if activated > 0:
            save_registry(records)
    except Exception:
        # Restore the previously approved files.
        for filename, previous_content in activation_backups.items():
            current_file = UPLOAD_DIR / filename

            if previous_content is None:
                current_file.unlink(missing_ok=True)
            else:
                current_file.write_bytes(previous_content)

        # Preserve the original pending updates for retry.
        records = original_records
        PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
        PENDING_FILE.write_text(
            json.dumps(pending, indent=4),
            encoding="utf-8",
        )

        raise

    PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)

    PENDING_FILE.write_text(
        json.dumps(remaining, indent=4),
        encoding="utf-8"
    )

    # Clean up candidates only after the registry and pending list are saved.
    for candidate_path in candidates_to_delete:
        candidate_path.unlink(missing_ok=True)


    return {
    "status": "success",
    "activated": activated,
    "remaining": len(remaining),
    "activated_versions": activated_versions,
    "message": f"Activated {activated} pending update(s)."
}