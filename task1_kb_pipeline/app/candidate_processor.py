
import shutil
import hashlib
from pathlib import Path
from datetime import datetime

from app.update_manager import evaluate_update
from app.pending_updates import save_pending_update


CANDIDATE_DIR = Path("data/candidates")
CANDIDATE_DIR.mkdir(parents=True, exist_ok=True)


def calculate_file_hash(file_path: Path) -> str:
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def evaluate_candidate(
    source_path: str,
    test_file: str | None = None,
    filename: str | None = None,
    document_status: str = "new",
    queue_for_activation: bool = True,
) -> dict:
    source = Path(source_path)

    if not source.is_file():
        raise FileNotFoundError(f"Source document not found: {source}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    candidate_path = (
        CANDIDATE_DIR / f"{source.stem}_{timestamp}{source.suffix}"
    )

    # Copy the source document into the candidate folder.
    shutil.copy2(source, candidate_path)

    try:
        # Run quality checks.
        result = evaluate_update(str(candidate_path), test_file)

        if result["decision"] == "rejected":
            candidate_path.unlink(missing_ok=True)
            result["candidate_path"] = None
            return result

        # Hash the exact candidate that passed the quality checks.
        file_hash = calculate_file_hash(candidate_path)
        target_filename = filename or source.name

        if queue_for_activation:
            save_pending_update(
                filename=target_filename,
                candidate_path=str(candidate_path),
                file_hash=file_hash,
                document_status=document_status,
            )

        result["candidate_path"] = str(candidate_path)
        result["queued_for_activation"] = queue_for_activation
        result["target_filename"] = target_filename
        return result

    except Exception:
        # Clean up the candidate if evaluation or queueing raises an error.
        candidate_path.unlink(missing_ok=True)
        raise
