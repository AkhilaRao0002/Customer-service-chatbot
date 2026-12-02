from fastapi import APIRouter, UploadFile, File
from pathlib import Path
import shutil
from app.validation import is_allowed_file
from app.duplicate_detection import calculate_upload_hash
from app.file_registry import (
    load_registry,
    save_registry,
    get_document_status,
    is_duplicate,
)
from app.candidate_processor import evaluate_candidate
from datetime import datetime
from app.scheduler import is_maintenance_window
from app.retry_manager import run_with_retries
from fastapi import Depends
from app.security import verify_api_key
from app.prompt_injection import detect_prompt_injection
from app.text_extraction import extract_text
from app.data_masking import mask_sensitive_data
from app.pending_updates import save_pending_update
from app.pending_activation import activate_pending_updates
import time
from app.monitoring import record_request

# router or document endpoints, instead of adding every endpoint in main we can add this router
router = APIRouter()

# path to save the uploaded file
UPLOAD_DIR = Path("final_knowledge_base/documents")
# make folder if it dosent exists
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# path to Quarentine invalid files
QUARANTINE_DIR = Path("data/quarantined")
QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

# path to store different versions of kb files
VERSIONS_DIR = Path("data/versions")
VERSIONS_DIR.mkdir(parents=True, exist_ok=True)

# path to store incoming documents for quality checks as candidates
CANDIDATE_DIR = Path("data/candidates")
CANDIDATE_DIR.mkdir(parents=True, exist_ok=True)

QUALITY_TEST_DIR = Path("final_knowledge_base/quality_tests")

QUALITY_TEST_FILES = {
    "course_enrollment.md": "course_enrollment.json",
    "learner_progress_and_certificates.md":
        "learner_progress_and_certificates.json",
    "live_classes_and_attendance.md":
        "live_classes_and_attendance.json",
    "payments_and_refunds.md": "payments_and_refunds.json",
    "technical_support.md": "technical_support.json",
    "edtech_faq.md": "edtech_faq.json",
    "study_group_guidelines.md": "study_group_guidelines.json",
}

def monitored_response(start_time: float, response: dict) -> dict:
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    status = response.get("status", "")
    success = status in {
    "uploaded", "modified", "pending", "unchanged", "duplicate"
}

    record_request(
        latency_ms=elapsed_ms,
        success=success,
        confidence=float(response.get("quality_score", 0.0)),
        escalated=False,
    )

    return response


#endpoint to upload file
@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    authorized: bool = Depends(verify_api_key)
):
    start_time = time.perf_counter()
    # 1. Safely obtain the filename
    filename = (file.filename or "").replace("\\", "/").split("/")[-1]

    if not filename:
        return monitored_response(
            start_time,
            {"status": "rejected", "message": "Missing filename."}
        )

    # 2. Validate file type before duplicate detection
    if not is_allowed_file(filename):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        quarantine_path = QUARANTINE_DIR / f"{timestamp}_{filename}"

        with open(quarantine_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return monitored_response(
            start_time,
            {
                "filename": filename,
                "status": "quarantined",
                "message": "Unsupported file type."
            }
        )

    # 3. Calculate hash and determine document status
    file_hash = calculate_upload_hash(file.file)
    document_status = get_document_status(filename, file_hash)
    records = load_registry()

    if document_status == "unchanged":
        return monitored_response(
            start_time,
            {
                "filename": filename,
                "status": "unchanged",
                "message": "Document is unchanged. Skipping reprocessing."
            }
        )

    # 4. Check whether identical content already exists
    print("Uploaded filename:", filename)
    print("Uploaded SHA256:", file_hash)
    if is_duplicate(file_hash, filename=filename):
        return monitored_response(
            start_time,
            {
                "filename": filename,
                "status": "duplicate",
                "message": "Identical content already exists under another filename."
            }
        )

    # 5. Save the upload to a temporary staging file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    staging_path = CANDIDATE_DIR / f"staging_{timestamp}{Path(filename).suffix}"

    try:
        with open(staging_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 6. Evaluate the candidate before activation

        # Check document content before quality evaluation
        try:
            document_text = extract_text(str(staging_path))

            masking_result = mask_sensitive_data(document_text)
            document_text = masking_result["masked_text"]
        except Exception as error:
            return monitored_response(
                start_time,
                {
                    "filename": filename,
                    "status": "rejected",
                    "message": f"Could not extract document text: {error}"
                }
            )

        injection_result = detect_prompt_injection(document_text)

        if injection_result["suspicious"]:
            return monitored_response(
                start_time,
                {
                    "filename": filename,
                    "status": "rejected",
                    "message": "Suspicious prompt-injection instructions detected.",
                    "matches": injection_result["matches"]
                }
            )

        test_filename = QUALITY_TEST_FILES.get(filename)

        if not test_filename:
            return monitored_response(
                start_time,
                {
                    "filename": filename,
                    "status": "rejected",
                    "message": (
                        "No EdTech quality-test mapping exists for this document. "
                        "Please configure its matching quality-test file."
                    )
                }
            )

        test_file = str(QUALITY_TEST_DIR / test_filename)

        if not Path(test_file).is_file():
            return monitored_response(
                start_time,
                {
                    "filename": filename,
                    "status": "rejected",
                    "message": "The configured EdTech quality-test file does not exist."
                }
            )
        result = run_with_retries(
            lambda: evaluate_candidate(
                str(staging_path),
                test_file=test_file,
                filename=filename,
                document_status=document_status,
                queue_for_activation=False,
            )
        )

        if result["decision"] != "accepted":
            records.append({
                "filename": filename,
                "sha256": file_hash,
                "status": "rejected",
                "location": None,
                "uploaded_at": datetime.now().isoformat()
            })
            save_registry(records)

            return monitored_response(
                start_time,
                {
                    "filename": filename,
                    "status": "rejected",
                    "message": result["message"],
                    "quality_score": result["quality_score"],
                    "failed_questions": result["failed_questions"]
                }
            )

        # 7.Activate only during the maintenance window

        if not is_maintenance_window():
            save_pending_update(
                filename=filename,
                candidate_path=result["candidate_path"],
                file_hash=file_hash,
                document_status=document_status
            )

            return monitored_response(
                start_time,
                {
                    "filename": filename,
                    "status": "pending",
                    "message": "Quality checks passed. Candidate saved and waiting for the maintenance window.",
                    "quality_score": result["quality_score"]
                }
            )


        # 8. Preserve the current version before activation
        file_path = UPLOAD_DIR / filename

        if document_status == "modified" and file_path.is_file():
            version_path = VERSIONS_DIR / (
                f"{file_path.stem}_{timestamp}{file_path.suffix}"
            )
            shutil.copy2(file_path, version_path)

        candidate_path = Path(result["candidate_path"])
        shutil.copy2(candidate_path, file_path)

        # 9. Record the accepted document
        records.append({
            "filename": filename,
            "sha256": file_hash,
            "status": document_status,
            "location": str(file_path),
            "uploaded_at": datetime.now().isoformat()
        })
        save_registry(records)

        return monitored_response(
            start_time,
            {
                "filename": filename,
                "sha256": file_hash,
                "status": "uploaded" if document_status == "new" else "modified",
                "message": "Quality checks passed. Candidate activated.",
                "quality_score": result["quality_score"]
            }
        )

    finally:
        # Remove the temporary staging file
        staging_path.unlink(missing_ok=True)



@router.post("/documents/activate-pending")
def activate_pending(
    authorized: bool = Depends(verify_api_key)
):
    return activate_pending_updates()