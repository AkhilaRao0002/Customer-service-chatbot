
import asyncio
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.evidence_comparator import compare_evidence
from app.evidence_extractor import extract_evidence
from app.ocr import extract_text, is_image_blurry
from app.security import (
    contains_suspicious_instruction_text,
    validate_upload,
)


router = APIRouter(prefix="/evidence", tags=["Evidence"])

UPLOAD_DIR = Path("data/uploads")
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
CHUNK_SIZE = 64 * 1024
PROCESSING_TIMEOUT_SECONDS = 30

logger = logging.getLogger(__name__)

# Demo implementation: jobs are held in memory.
# Jobs are lost if the server restarts.
JOBS: dict[str, dict[str, Any]] = {}

# Resolved paths currently being uploaded or processed.
# Automatic cleanup must not delete these files.
ACTIVE_UPLOADS: set[Path] = set()


def _safe_log(event: str, file_type: str | None = None) -> None:
    """Log safe metadata only, never customer content."""
    logger.info(
        "evidence_event=%s file_type=%s",
        event,
        file_type or "unknown",
    )


def _analyze_saved_file(
    message: str,
    file_path: Path,
) -> dict[str, Any]:
    """Run OCR and evidence comparison without logging customer content."""
    extracted_text = extract_text(file_path)

    if not extracted_text.strip():
        return {
            "ok": False,
            "status_code": 422,
            "detail": (
                "No readable text was detected. Please upload a clearer "
                "image or another copy of the document."
            ),
        }

    if file_path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
        if is_image_blurry(file_path):
            return {
                "ok": True,
                "data": {
                    "status": "clarification_required",
                    "clarification_required": True,
                    "message": (
                        "The uploaded image appears blurry. "
                        "Please upload a clearer image before we "
                        "compare the evidence."
                    ),
                    "message_evidence": None,
                    "document_evidence": None,
                    "matches": [],
                    "conflicts": [],
                    "unverified": [],
                    "security_warning": None,
                },
            }


    suspicious_text = contains_suspicious_instruction_text(extracted_text)

    if suspicious_text:
        return {
            "ok": False,
            "status_code": 400,
            "detail": (
                "Suspicious instruction-like text was detected in the "
                "uploaded file. Please upload a clean document."
            ),
        }

    document_evidence = extract_evidence(extracted_text)
    comparison = compare_evidence(message, document_evidence)
    comparison["security_warning"] = None

    result = {
        "status": comparison["status"],
        "clarification_required": comparison["clarification_required"],
        "message_evidence": comparison["message_evidence"],
        "document_evidence": comparison["document_evidence"],
        "matches": comparison["matches"],
        "conflicts": comparison["conflicts"],
        "unverified": comparison["unverified"],
        "security_warning": comparison["security_warning"],
        "message": (
            "Please clarify the conflicting or missing information."
            if comparison["clarification_required"]
            else "The provided evidence is consistent."
        ),
    }

    return {"ok": True, "data": result}


async def _run_job(
    job_id: str,
    message: str,
    file_path: Path,
    file_type: str,
) -> dict[str, Any]:
    """Process a job and retain its file only after successful processing."""
    analysis_succeeded = False

    JOBS[job_id] = {
        "status": "processing",
        "notification": {
            "status": "pending",
            "message": "Your evidence is being processed.",
        },
    }

    try:
        outcome = await asyncio.to_thread(
            _analyze_saved_file,
            message,
            file_path,
        )

        if outcome["ok"]:
            analysis_succeeded = True

            JOBS[job_id] = {
                "status": "completed",
                "result": outcome["data"],
                "notification": {
                    "status": "ready",
                    "message": "Your evidence analysis is complete.",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            }
            _safe_log("analysis_completed", file_type)

        else:
            JOBS[job_id] = {
                "status": "failed",
                "error": outcome["detail"],
                "notification": {
                    "status": "ready",
                    "message": (
                        "Evidence processing failed. Please try another file."
                    ),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            }
            _safe_log("analysis_failed", file_type)

        return outcome

    except Exception:
        # Do not log exception text: it could contain sensitive information.
        logger.error("Evidence background job failed.")

        failure = {
            "ok": False,
            "status_code": 500,
            "detail": "Evidence processing failed. Please try another file.",
        }

        JOBS[job_id] = {
            "status": "failed",
            "error": failure["detail"],
            "notification": {
                "status": "ready",
                "message": (
                    "Evidence processing failed. Please try another file."
                ),
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        }

        return failure

    finally:
        # Failed or unreadable uploads are removed immediately.
        # Successfully processed uploads remain until retention expiry.
        if not analysis_succeeded:
            try:
                file_path.unlink(missing_ok=True)
            except OSError:
                logger.error("Temporary upload cleanup failed.")

        ACTIVE_UPLOADS.discard(file_path.resolve())


@router.post("/analyze")
async def analyze_evidence(
    message: str = Form(..., min_length=1, max_length=5000),
    file: UploadFile = File(...),
):
    """Validate an upload and process it inline or as a background job."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()
    allowed_extensions = {".png", ".jpg", ".jpeg", ".pdf"}

    if extension not in allowed_extensions:
        await file.close()
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type. Upload PNG, JPG, JPEG or PDF.",
        )

    stored_path = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"
    resolved_path = stored_path.resolve()

    # Register the file before writing so cleanup can protect it.
    ACTIVE_UPLOADS.add(resolved_path)

    background_owns_file = False

    try:
        total_bytes = 0

        with stored_path.open("xb") as destination:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break

                total_bytes += len(chunk)

                if total_bytes > MAX_FILE_SIZE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the 10 MB upload limit.",
                    )

                destination.write(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        validation = validate_upload(stored_path)

        if not validation.accepted:
            _safe_log("upload_rejected", extension)
            raise HTTPException(
                status_code=400,
                detail=validation.reason,
            )

        job_id = uuid.uuid4().hex
        JOBS[job_id] = {"status": "queued"}

        task = asyncio.create_task(
            _run_job(
                job_id,
                message,
                stored_path,
                validation.file_type,
            )
        )
        background_owns_file = True

        try:
            outcome = await asyncio.wait_for(
                asyncio.shield(task),
                timeout=PROCESSING_TIMEOUT_SECONDS,
            )

        except TimeoutError:
            _safe_log(
                "analysis_moved_to_background",
                validation.file_type,
            )

            return JSONResponse(
                status_code=202,
                content={
                    "job_id": job_id,
                    "status": JOBS.get(job_id, {}).get(
                        "status",
                        "processing",
                    ),
                    "status_url": f"/evidence/jobs/{job_id}",
                    "message": (
                        "Processing is taking longer than 30 seconds. "
                        "Check the job status URL for the result."
                    ),
                },
            )

        if not outcome["ok"]:
            raise HTTPException(
                status_code=outcome["status_code"],
                detail=outcome["detail"],
            )

        return outcome["data"]

    except HTTPException:
        raise

    except Exception:
        logger.error("Evidence request failed.")
        raise HTTPException(
            status_code=500,
            detail="Evidence processing failed. Please try another file.",
        )

    finally:
        await file.close()

        # If no background job took ownership, delete the file immediately.
        if not background_owns_file:
            try:
                stored_path.unlink(missing_ok=True)
            except OSError:
                logger.error("Temporary upload cleanup failed.")
            finally:
                ACTIVE_UPLOADS.discard(resolved_path)


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Check the status and result of a background job."""
    job = JOBS.get(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found. It may have expired or the server restarted.",
        )

    response: dict[str, Any] = {
        "job_id": job_id,
        "status": job["status"],
        "notification": job.get(
            "notification",
            {
                "status": "pending",
                "message": "Your evidence is being processed.",
            },
        ),
    }

    if job["status"] == "completed":
        response["result"] = job["result"]
    elif job["status"] == "failed":
        response["error"] = job["error"]
    else:
        response["message"] = "Your evidence is still being processed."

    return response
