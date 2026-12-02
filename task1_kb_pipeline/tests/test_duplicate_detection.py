import tempfile
from pathlib import Path
from unittest.mock import patch

from app.file_registry import save_registry, is_duplicate


def test_duplicate_detection():
    with tempfile.TemporaryDirectory() as temp_dir:
        test_dir = Path(temp_dir)
        test_registry = test_dir / "file_registry.json"
        active_file = test_dir / "faq.txt"
        active_file.write_text(
            "Sample FAQ content", encoding="utf-8"
        )

        records = [
            {
                "filename": "faq.txt",
                "sha256": "abc123",
                "status": "uploaded",
                "location": str(active_file),
                "uploaded_at": "2026-10-14T10:00:00",
            },
            {
                "filename": "rejected.txt",
                "sha256": "rejectedhash",
                "status": "rejected",
                "location": None,
                "uploaded_at": "2026-10-14T10:01:00",
            },
        ]

        with patch("app.file_registry.REGISTRY_FILE", test_registry):
            save_registry(records)

            assert is_duplicate(
                "ABC123", filename="another_faq.txt"
            ) is True

            assert is_duplicate(
                "abc123", filename="faq.txt"
            ) is False

            assert is_duplicate(
                "rejectedhash", filename="new_file.txt"
            ) is False