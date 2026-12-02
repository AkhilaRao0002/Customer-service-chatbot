import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from app.pending_activation import activate_pending_updates


def test_pending_hash_mismatch_prevents_activation():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)

        candidate = temp / "candidate.txt"
        candidate.write_text(
            "Modified candidate content", encoding="utf-8"
        )

        pending = [{
            "filename": "test.txt",
            "candidate_path": str(candidate),
            "sha256": "incorrect_hash",
            "document_status": "new",
            "created_at": "test",
        }]

        with (
            patch(
                "app.pending_activation.is_maintenance_window",
                return_value=True,
            ),
            patch(
                "app.pending_activation.load_pending_updates",
                return_value=pending,
            ),
            patch(
                "app.pending_activation.load_registry",
                return_value=[],
            ),
            patch("app.pending_activation.save_registry"),
            patch(
                "app.pending_activation.PENDING_FILE",
                temp / "pending_updates.json",
            ),
            patch(
                "app.pending_activation.UPLOAD_DIR",
                temp / "incoming",
            ),
            patch(
                "app.pending_activation.VERSIONS_DIR",
                temp / "versions",
            ),
        ):
            result = activate_pending_updates()

        remaining = json.loads(
            (temp / "pending_updates.json").read_text(encoding="utf-8")
        )

        assert result["activated"] == 0
        assert result["remaining"] == 1
        assert remaining[0]["filename"] == "test.txt"
        assert candidate.exists()