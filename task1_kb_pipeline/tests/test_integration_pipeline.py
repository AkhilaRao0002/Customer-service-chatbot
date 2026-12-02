
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
import os
from fastapi.testclient import TestClient

from app.main import app


def test_approved_upload_enters_pending_queue(tmp_path):
    incoming = tmp_path / "incoming"
    candidates = tmp_path / "candidates"
    quarantine = tmp_path / "quarantined"
    versions = tmp_path / "versions"
    pending_file = tmp_path / "pending_updates.json"
    registry_file = tmp_path / "registry.json"

    for folder in (incoming, candidates, quarantine, versions):
        folder.mkdir()

    upload_content = (
        b"LearnSphere support hours are Monday to Friday, "
        b"9 AM to 6 PM."
    )

    candidate = candidates / "learnsphere_candidate.txt"
    candidate.write_bytes(upload_content)
    content_hash = hashlib.sha256(upload_content).hexdigest()

    approved_result = {
        "decision": "accepted",
        "quality_score": 1.0,
        "failed_questions": [],
        "message": "Quality checks passed.",
        "candidate_path": str(candidate),
    }

    def save_pending_update(
        filename, candidate_path, file_hash, document_status
    ):
        existing = []
        if pending_file.exists():
            existing = json.loads(
                pending_file.read_text(encoding="utf-8")
            )

        existing.append({
            "filename": filename,
            "candidate_path": str(candidate_path),
            "sha256": file_hash,
            "document_status": document_status,
            "created_at": "test",
        })

        pending_file.write_text(
            json.dumps(existing, indent=2),
            encoding="utf-8",
        )

    with (
        patch.dict("os.environ", {"KB_API_KEY": "local-test-key-123"}),
        patch("app.api.document.UPLOAD_DIR", incoming),
        patch("app.api.document.CANDIDATE_DIR", candidates),
        patch("app.api.document.QUARANTINE_DIR", quarantine),
        patch("app.api.document.VERSIONS_DIR", versions),
        patch(
            "app.api.document.load_registry",
            return_value=[],
        ),
        patch(
            "app.api.document.save_registry",
            side_effect=lambda records: registry_file.write_text(
                json.dumps(records, indent=2),
                encoding="utf-8",
            ),
        ),
        patch(
            "app.api.document.get_document_status",
            return_value="new",
        ),
        patch(
            "app.api.document.is_duplicate",
            return_value=False,
        ),
        patch(
            "app.api.document.evaluate_candidate",
            return_value=approved_result,
        ),
        patch(
            "app.api.document.is_maintenance_window",
            return_value=False,
        ),
        patch(
            "app.api.document.save_pending_update",
            side_effect=save_pending_update,
        ),
        patch(
            "app.api.document.detect_prompt_injection",
            return_value={"suspicious": False, "matches": []},
        ),
        patch(
            "app.api.document.extract_text",
            return_value=upload_content.decode("utf-8"),
        ),
        patch(
            "app.api.document.mask_sensitive_data",
            return_value={
                "masked_text": upload_content.decode("utf-8")
            },
        ),
        patch(
            "app.api.document.run_with_retries",
            side_effect=lambda operation: operation(),
        ),
    ):
        client = TestClient(app)

        response = client.post(
            "/documents/upload",
            headers={"X-API-Key": "local-test-key-123"},
            files={
                "file": (
                    "edtech_faq.md",
                    upload_content,
                    "text/markdown",
                )
            },
        )

    assert response.status_code == 200, (
    f"HTTP {response.status_code}: {response.text}"
)
    assert response.json()["status"] == "pending"
    assert not (incoming / "learnsphere_faq.txt").exists()

    pending = json.loads(
        pending_file.read_text(encoding="utf-8")
    )

    assert len(pending) == 1
    assert pending[0]["filename"] == "edtech_faq.md"
    assert pending[0]["sha256"] == content_hash
    assert Path(pending[0]["candidate_path"]).is_file()
