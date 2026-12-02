
from pathlib import Path
from unittest.mock import patch

from app.rollback import rollback_document


def test_rollback_restores_previous_version_and_preserves_current(
    tmp_path,
):
    incoming = tmp_path / "incoming"
    versions = tmp_path / "versions"
    incoming.mkdir()
    versions.mkdir()

    current_file = incoming / "faq.txt"
    current_file.write_text("New approved content", encoding="utf-8")

    old_version = versions / "faq_old.txt"
    old_version.write_text("Previous approved content", encoding="utf-8")

    with (
        patch("app.rollback.UPLOAD_DIR", incoming),
        patch("app.rollback.VERSIONS_DIR", versions),
    ):
        result = rollback_document("faq.txt", "faq_old.txt")

    assert result["status"] == "rolled_back"
    assert current_file.read_text(encoding="utf-8") == (
        "Previous approved content"
    )

    backup = versions / "before_rollback_faq.txt"
    assert backup.is_file()
    assert backup.read_text(encoding="utf-8") == "New approved content"


def test_rollback_missing_version_raises_error(tmp_path):
    incoming = tmp_path / "incoming"
    versions = tmp_path / "versions"
    incoming.mkdir()
    versions.mkdir()

    with (
        patch("app.rollback.UPLOAD_DIR", incoming),
        patch("app.rollback.VERSIONS_DIR", versions),
    ):
        try:
            rollback_document("faq.txt", "missing_version.txt")
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("Expected FileNotFoundError")


import hashlib
import json


def test_rollback_updates_registry_hash(tmp_path):
    incoming = tmp_path / "incoming"
    versions = tmp_path / "versions"
    data = tmp_path / "data"

    incoming.mkdir()
    versions.mkdir()
    data.mkdir()

    current_file = incoming / "faq.txt"
    current_file.write_text("New approved content", encoding="utf-8")

    old_version = versions / "faq_old.txt"
    old_version.write_text("Previous approved content", encoding="utf-8")

    registry_file = data / "file_registry.json"
    registry_file.write_text(
        json.dumps([
            {
                "filename": "faq.txt",
                "sha256": hashlib.sha256(
                    b"New approved content"
                ).hexdigest(),
                "status": "modified",
                "location": str(current_file),
            }
        ]),
        encoding="utf-8",
    )

    with (
        patch("app.rollback.UPLOAD_DIR", incoming),
        patch("app.rollback.VERSIONS_DIR", versions),
        patch("app.file_registry.REGISTRY_FILE", registry_file),
    ):
        result = rollback_document("faq.txt", "faq_old.txt")

    restored_hash = hashlib.sha256(
        b"Previous approved content"
    ).hexdigest()

    updated_registry = json.loads(
        registry_file.read_text(encoding="utf-8")
    )

    assert result["status"] == "rolled_back"
    assert result["sha256"] == restored_hash
    assert updated_registry[0]["sha256"] == restored_hash
    assert updated_registry[0]["location"] == str(current_file)

def test_deactivate_new_document_after_failed_health_check(tmp_path):
    from app.rollback import deactivate_new_document

    incoming = tmp_path / "incoming"
    versions = tmp_path / "versions"
    data = tmp_path / "data"

    incoming.mkdir()
    versions.mkdir()
    data.mkdir()

    new_file = incoming / "new_faq.txt"
    new_file.write_text("Unhealthy new content", encoding="utf-8")

    registry_file = data / "file_registry.json"
    registry_file.write_text(
        json.dumps([
            {
                "filename": "new_faq.txt",
                "sha256": hashlib.sha256(
                    b"Unhealthy new content"
                ).hexdigest(),
                "status": "new",
                "location": str(new_file),
            }
        ]),
        encoding="utf-8",
    )

    with (
        patch("app.rollback.UPLOAD_DIR", incoming),
        patch("app.rollback.VERSIONS_DIR", versions),
        patch("app.file_registry.REGISTRY_FILE", registry_file),
    ):
        result = deactivate_new_document("new_faq.txt")

    updated_registry = json.loads(
        registry_file.read_text(encoding="utf-8")
    )

    assert result["status"] == "rolled_back"
    assert not new_file.exists()
    assert (
        versions / "before_rollback_new_faq.txt"
    ).read_text(encoding="utf-8") == "Unhealthy new content"
    assert updated_registry[0]["status"] == "rolled_back"
    assert updated_registry[0]["location"] is None
