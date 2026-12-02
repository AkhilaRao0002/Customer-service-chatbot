
import hashlib
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

from app.pending_activation import activate_pending_updates


def test_activation_failure_preserves_old_content():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        incoming = root / "incoming"
        versions = root / "versions"
        candidates = root / "candidates"

        incoming.mkdir()
        versions.mkdir()
        candidates.mkdir()

        active_file = incoming / "faq.txt"
        active_file.write_text(
            "Old approved content", encoding="utf-8"
        )

        candidate = candidates / "faq_candidate.txt"
        candidate.write_text(
            "New approved content", encoding="utf-8"
        )

        pending = [{
            "filename": "faq.txt",
            "candidate_path": str(candidate),
            "sha256": hashlib.sha256(
                candidate.read_bytes()
            ).hexdigest(),
            "document_status": "modified",
            "created_at": "test",
        }]

        original_copy2 = shutil.copy2

        def fail_candidate_copy(source, destination, *args, **kwargs):
            if Path(source) == candidate:
                raise OSError("Simulated candidate-copy failure")
            return original_copy2(
                source, destination, *args, **kwargs
            )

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
                root / "pending.json",
            ),
            patch("app.pending_activation.UPLOAD_DIR", incoming),
            patch("app.pending_activation.VERSIONS_DIR", versions),
            patch(
                "app.pending_activation.shutil.copy2",
                side_effect=fail_candidate_copy,
            ),
        ):
            result = activate_pending_updates()

        assert result["activated"] == 0
        assert active_file.read_text(encoding="utf-8") == (
            "Old approved content"
        )
        assert result["remaining"] == 1
