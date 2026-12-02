
from pathlib import Path

from app.update_manager import evaluate_update
from app.candidate_processor import evaluate_candidate


def test_update_evaluation_returns_expected_fields():
    file_path = Path("sample_knowledge_base/faq.txt")

    assert file_path.is_file(), "Sample FAQ file is missing"

    result = evaluate_update(str(file_path))

    assert isinstance(result, dict)
    assert "decision" in result
    assert "message" in result
    assert "quality_score" in result
    assert "failed_questions" in result

    assert result["decision"] in {
        "approve",
        "reject",
        "approved",
        "rejected",
        "accepted",
    }
    assert isinstance(result["message"], str)
    assert isinstance(result["failed_questions"], list)


def test_candidate_evaluation_returns_result():
    candidate_file = Path("data/incoming/faq.txt")

    if not candidate_file.is_file():
        return

    result = evaluate_candidate(str(candidate_file))

    assert isinstance(result, dict)
    assert result, "Candidate evaluation returned an empty result"
