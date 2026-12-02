
import hashlib
from pathlib import Path
from unittest.mock import patch

from app.file_registry import get_document_status


def test_document_status_detection(tmp_path):
    # Create a temporary incoming directory and active document.
    incoming_dir = tmp_path / "data" / "incoming"
    incoming_dir.mkdir(parents=True)

    active_file = incoming_dir / "faq.txt"
    active_content = b"Original FAQ content"
    active_file.write_bytes(active_content)

    active_hash = hashlib.sha256(active_content).hexdigest()
    modified_hash = hashlib.sha256(b"Updated FAQ content").hexdigest()
    new_hash = hashlib.sha256(b"New document content").hexdigest()

    records = [
        {
            "filename": "faq.txt",
            "sha256": active_hash,
            "status": "modified",
            "location": str(active_file),
        }
    ]

    # Redirect the function's canonical incoming path to our test directory.
    original_resolve = Path.resolve

    def resolve_test_path(path, *args, **kwargs):
        path = original_resolve(path, *args, **kwargs)
        if path == original_resolve(Path("data/incoming/faq.txt")):
            return active_file.resolve()
        return path

    with (
        patch("app.file_registry.load_registry", return_value=records),
        patch("app.file_registry.Path.resolve", resolve_test_path),
    ):
        same_content = get_document_status("faq.txt", active_hash)
        modified_content = get_document_status("faq.txt", modified_hash)
        new_document = get_document_status("new_document.txt", new_hash)

    assert same_content == "unchanged"
    assert modified_content == "modified"
    assert new_document == "new"
