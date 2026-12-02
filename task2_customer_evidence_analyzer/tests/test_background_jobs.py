
import time
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import app.api.evidence as evidence_api
from app.main import app


def test_slow_analysis_returns_job_id():
    pdf_path = Path("data/sample_invoice.pdf")
    assert pdf_path.exists(), "Create the sample PDF first."

    def slow_analysis(message, file_path):
        time.sleep(1)
        return {
            "ok": True,
            "data": {
                "status": "consistent",
                "clarification_required": False,
                "message_evidence": {},
                "document_evidence": {},
                "matches": [],
                "conflicts": [],
                "unverified": [],
                "security_warning": None,
                "message": "The provided evidence is consistent.",
            },
        }

    with TestClient(app) as client:
        with (
            patch.object(
                evidence_api,
                "_analyze_saved_file",
                side_effect=slow_analysis,
            ),
            patch.object(
                evidence_api,
                "PROCESSING_TIMEOUT_SECONDS",
                0.1,
            ),
        ):
            with pdf_path.open("rb") as pdf:
                response = client.post(
                    "/evidence/analyze",
                    data={
                        "message": (
                            "Order ID: ORD-12345, Date: 2026-10-22, "
                            "Product: Wireless Mouse, Amount: INR 1499.00, "
                            "Error Code: E204"
                        )
                    },
                    files={
                        "file": (
                            "sample_invoice.pdf",
                            pdf,
                            "application/pdf",
                        )
                    },
                )

            assert response.status_code == 202, response.text

            body = response.json()
            assert body["job_id"]
            assert body["status_url"] == (
                f"/evidence/jobs/{body['job_id']}"
            )

            # Wait for the simulated background processing to finish.
            deadline = time.time() + 5
            status_response = None

            while time.time() < deadline:
                status_response = client.get(body["status_url"])

                if status_response.json()["status"] in {
                    "completed",
                    "failed",
                }:
                    break

                time.sleep(0.05)

            assert status_response is not None
            assert status_response.status_code == 200

            job_result = status_response.json()

            assert job_result["status"] == "completed"
            assert job_result["result"]["status"] == "consistent"

            assert job_result["notification"]["status"] == "ready"
            assert job_result["notification"]["message"] == (
                "Your evidence analysis is complete."
            )
            assert job_result["notification"]["created_at"]

            print("PASS: Slow analysis returned a job ID and completed.")


if __name__ == "__main__":
    test_slow_analysis_returns_job_id()


def test_completed_job_status_returns_result_and_notification():
    job_id = "test-completed-job"

    evidence_api.JOBS[job_id] = {
        "status": "completed",
        "result": {
            "status": "consistent",
            "clarification_required": False,
            "message": "The provided evidence is consistent.",
        },
        "notification": {
            "status": "ready",
            "message": "Your evidence analysis is complete.",
            "created_at": "2026-10-23T10:00:00+00:00",
        },
    }

    try:
        with TestClient(app) as client:
            response = client.get(f"/evidence/jobs/{job_id}")

        assert response.status_code == 200

        body = response.json()
        assert body["job_id"] == job_id
        assert body["status"] == "completed"
        assert body["result"]["status"] == "consistent"
        assert body["notification"]["status"] == "ready"
        assert body["notification"]["created_at"]

    finally:
        evidence_api.JOBS.pop(job_id, None)


def test_unknown_job_id_returns_404():
    job_id = "job-that-does-not-exist"

    evidence_api.JOBS.pop(job_id, None)

    with TestClient(app) as client:
        response = client.get(f"/evidence/jobs/{job_id}")

    assert response.status_code == 404
    assert "Job not found" in response.json()["detail"]


def test_failed_background_job_cleans_up_uploaded_file(tmp_path):
    import asyncio

    job_id = "test-failed-job"
    upload_path = tmp_path / "failed_invoice.pdf"
    upload_path.write_bytes(b"temporary test upload")

    resolved_path = upload_path.resolve()
    evidence_api.ACTIVE_UPLOADS.add(resolved_path)

    async def run_test():
        with patch.object(
            evidence_api,
            "_analyze_saved_file",
            side_effect=RuntimeError("Sensitive internal details"),
        ):
            outcome = await evidence_api._run_job(
                job_id=job_id,
                message="Test customer message",
                file_path=upload_path,
                file_type=".pdf",
            )

        assert outcome["ok"] is False
        assert outcome["status_code"] == 500
        assert outcome["detail"] == (
            "Evidence processing failed. Please try another file."
        )

        job = evidence_api.JOBS[job_id]
        assert job["status"] == "failed"
        assert job["error"] == (
            "Evidence processing failed. Please try another file."
        )
        assert job["notification"]["status"] == "ready"
        assert job["notification"]["created_at"]

        assert not upload_path.exists()
        assert resolved_path not in evidence_api.ACTIVE_UPLOADS

    try:
        asyncio.run(run_test())
    finally:
        evidence_api.JOBS.pop(job_id, None)
        evidence_api.ACTIVE_UPLOADS.discard(resolved_path)
