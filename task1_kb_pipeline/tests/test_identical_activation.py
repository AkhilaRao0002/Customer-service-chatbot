import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from app.pending_activation import activate_pending_updates


def test_identical_candidate_is_skipped_without_backup(tmp_path):
    production = tmp_path / "documents"
    versions = tmp_path / "versions"
    candidates = tmp_path / "candidates"

    production.mkdir()
    versions.mkdir()
    candidates.mkdir()

    content = "Already approved knowledge-base content"
    active_file = production / "faq.txt"
    active_file.write_text(content, encoding="utf-8")

    candidate = candidates / "faq_candidate.txt"
    candidate.write_text(content, encoding="utf-8")

    file_hash = hashlib.sha256(candidate.read_bytes()).hexdigest()

    pending = [{
        "filename": "faq.txt",
        "candidate_path": str(candidate),
        "sha256": file_hash,
        "document_status": "new",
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
        patch("app.pending_activation.save_registry") as save_registry,
        patch("app.pending_activation.PENDING_FILE", pending_file),
        patch("app.pending_activation.UPLOAD_DIR", production),
        patch("app.pending_activation.VERSIONS_DIR", versions),
    ):
        result = activate_pending_updates()

    assert result["activated"] == 0
    assert result["remaining"] == 0
    assert active_file.read_text(encoding="utf-8") == content
    assert list(versions.iterdir()) == []
    save_registry.assert_not_called()
    assert json.loads(pending_file.read_text(encoding="utf-8")) == []