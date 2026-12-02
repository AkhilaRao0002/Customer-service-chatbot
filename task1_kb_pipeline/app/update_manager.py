
from app.quality_checker import check_document_quality


def evaluate_update(
    file_path: str,
    test_file: str | None = None
) -> dict:
    # Use the configured quality tests for this document
    if test_file is None:
        result = check_document_quality(file_path)
    else:
        result = check_document_quality(file_path, test_file)

    # Accept only when every quality check passes
    if result["quality_passed"]:
        decision = "accepted"
        message = "Quality tests passed. Update can proceed."
    else:
        decision = "rejected"
        message = "Quality tests failed. Update must not be activated."

    return {
        "decision": decision,
        "message": message,
        "quality_score": result["score"],
        "failed_questions": result["failed_questions"]
    }
