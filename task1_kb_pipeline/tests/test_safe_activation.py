
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from app.pending_activation import activate_pending_updates


def test_safe_activation_updates_content_and_saves_previous_version(
    tmp_path,
):
    incoming = tmp_path / "incoming"
    versions = tmp_path / "versions"
    candidates = tmp_path / "candidates"
    incoming.mkdir()
    versions.mkdir()
    candidates.mkdir()

    active_file = incoming / "faq.txt"
    active_file.write_text("Old approved content", encoding="utf-8")

    candidate = candidates / "faq_candidate.txt"
    candidate.write_text("New approved content", encoding="utf-8")
    candidate_hash = hashlib.sha256(candidate.read_bytes()).hexdigest()

    pending = [{
        "filename": "faq.txt",
        "candidate_path": str(candidate),
        "sha256": candidate_hash,
        "document_status": "modified",
        "created_at": "test",
    }]

    pending_file = tmp_path / "pending.json"

    with (
        patch(
            "app.pending_activation.is_maintenance_window",
            return_value=True,
        ),
        patch(
            "app.pending_activation.load_pending_updates",
            return_value=pending,
        ),
        patch("app.pending_activation.load_registry", return_value=[]),
        patch("app.pending_activation.save_registry"),
        patch("app.pending_activation.PENDING_FILE", pending_file),
        patch("app.pending_activation.UPLOAD_DIR", incoming),
        patch("app.pending_activation.VERSIONS_DIR", versions),
    ):
        result = activate_pending_updates()

    assert result["activated"] == 1
    assert active_file.read_text(encoding="utf-8") == "New approved content"

    saved_versions = list(versions.glob("faq_*.txt"))
    assert len(saved_versions) == 1
    assert saved_versions[0].read_text(encoding="utf-8") == (
        "Old approved content"
    )

    assert pending_file.is_file()
    assert json.loads(pending_file.read_text(encoding="utf-8")) == []
    assert not candidate.exists()
