
from pathlib import Path

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, raise_server_exceptions=True)

API_KEY = "test-api-key"
FILE_PATH = Path(__file__).resolve().parents[1] / "data" / "test_backup" / "integration_test_complete.txt"


def test_upload_without_api_key_is_rejected():
    with FILE_PATH.open("rb") as file:
        response = client.post(
            "/documents/upload",
            files={"file": (FILE_PATH.name, file, "text/plain")},
        )

    assert response.status_code in (401, 403)


def test_upload_with_wrong_api_key_is_rejected():
    with FILE_PATH.open("rb") as file:
        response = client.post(
            "/documents/upload",
            headers={"X-API-Key": "wrong-test-key"},
            files={"file": (FILE_PATH.name, file, "text/plain")},
        )

    assert response.status_code in (401, 403)


def test_authorized_upload():
    with FILE_PATH.open("rb") as file:
        response = client.post(
            "/documents/upload",
            headers={"X-API-Key": API_KEY},
            files={"file": (FILE_PATH.name, file, "text/plain")},
        )
    print("STATUS:", response.status_code)
    print("RESPONSE BODY:", response.text)
    assert response.status_code in (200, 201)
