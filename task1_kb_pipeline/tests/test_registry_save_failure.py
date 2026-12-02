
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from app.pending_activation import activate_pending_updates


def test_registry_save_failure_preserves_old_content(tmp_path):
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

    pending = [
        {
            "filename": "faq.txt",
            "candidate_path": str(candidate),
            "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
            "document_status": "modified",
            "created_at": "test",
        }
    ]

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
        patch(
            "app.pending_activation.save_registry",
            side_effect=OSError("Simulated registry failure"),
        ),
        patch("app.pending_activation.PENDING_FILE", pending_file),
        patch("app.pending_activation.UPLOAD_DIR", incoming),
        patch("app.pending_activation.VERSIONS_DIR", versions),
    ):
        try:
            activate_pending_updates()
        except OSError:
            pass

    # The previous approved content must remain intact.
    assert active_file.read_text(encoding="utf-8") == "Old approved content"

    # The candidate should remain available for recovery.
    assert candidate.exists()

    # The pending update should remain available for retry.
    assert pending_file.exists()
    remaining = json.loads(pending_file.read_text(encoding="utf-8"))
    assert remaining[0]["filename"] == "faq.txt"
