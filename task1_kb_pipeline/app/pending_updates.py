
import json
from pathlib import Path
from datetime import datetime

PENDING_FILE = Path("data/pending_updates.json")
PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)


def load_pending_updates() -> list:
    if not PENDING_FILE.exists():
        return []

    with open(PENDING_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_pending_update(
    filename: str,
    candidate_path: str,
    file_hash: str,
    document_status: str
) -> None:
    pending = load_pending_updates()

    # Replace an older pending update for the same filename
    pending = [
        item for item in pending
        if item["filename"] != filename
    ]

    pending.append({
        "filename": filename,
        "candidate_path": candidate_path,
        "sha256": file_hash,
        "document_status": document_status,
        "created_at": datetime.now().isoformat()
    })

    PENDING_FILE.write_text(
        json.dumps(pending, indent=4),
        encoding="utf-8"
    )