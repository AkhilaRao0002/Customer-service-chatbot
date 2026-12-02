"""Quality checks for candidate knowledge-base documents.

The checker compares each configured expected answer with the most relevant
document section. It requires both semantic similarity and coverage of
important expected terms, and it checks that expected numeric facts are present.

Keep the QA JSON files reviewed and approved: automated similarity checks are
a guardrail, not a guarantee that every factual error can be detected.
"""

import json
import re
from pathlib import Path
from typing import Any

from sentence_transformers import SentenceTransformer, util

from app.data_masking import mask_sensitive_data
from app.text_extraction import extract_text
from app.text_chunking import chunk_text


TEST_FILE = Path("sample_knowledge_base/quality_tests.json")
SIMILARITY_THRESHOLD = 0.70
MIN_TERM_COVERAGE = 0.50

# Load the embedding model once per process.
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def normalize_text(text: str) -> str:
    """Lowercase text and remove punctuation/extra whitespace."""
    text = str(text).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_document_into_chunks(document_text: str) -> list[str]:
    """Split FAQ, Markdown, numbered, or unstructured text into sections."""
    document_text = document_text.lstrip("\ufeff").strip()
    if not document_text:
        return []

    # FAQ documents with explicit Q:/A: entries.
    qa_pattern = re.compile(
        r"(?ims)^\s*Q:\s*(.*?)\s*\n\s*A:\s*(.*?)(?=^\s*Q:|\Z)"
    )
    qa_matches = list(qa_pattern.finditer(document_text))
    if qa_matches:
        return [
            f"Q: {match.group(1).strip()}\nA: {match.group(2).strip()}"
            for match in qa_matches
        ]

    # Markdown headings: each heading and its following content form a section.
    sections = re.split(r"(?m)(?=^#{1,6}\s+)", document_text)
    chunks = [
        section.strip()
        for section in sections
        if section.strip() and re.match(r"^\s*#{1,6}\s+", section)
    ]
    if chunks:
        return chunks

    # Numbered documents, where each numbered item starts a section.
    sections = re.split(r"(?m)(?=^\s*\d+[.)]\s+)", document_text)
    chunks = [
        section.strip()
        for section in sections
        if section.strip() and re.match(r"^\s*\d+[.)]\s+", section)
    ]
    if chunks:
        return chunks

    # Final fallback for plain text.
    fallback_chunks = chunk_text(document_text)
    return [str(chunk).strip() for chunk in fallback_chunks if str(chunk).strip()]


def select_best_section(
    question: str,
    chunks: list[str],
    chunk_embeddings: Any | None = None,
) -> str:
    """Choose the most relevant section using semantic and keyword scores."""
    if not chunks:
        return ""

    if chunk_embeddings is None:
        chunk_embeddings = model.encode(chunks, convert_to_tensor=True)

    question_embedding = model.encode(question, convert_to_tensor=True)
    similarities = util.cos_sim(question_embedding, chunk_embeddings)[0]

    stop_words = {
        "how", "what", "when", "where", "why", "who", "should", "can",
        "could", "would", "the", "a", "an", "is", "are", "do", "does",
        "to", "for", "in", "on", "of", "and", "or", "their", "they",
        "it", "be", "i", "my", "me", "we", "our", "you", "your",
        "learners", "members", "please", "tell",
    }
    question_terms = set(normalize_text(question).split()) - stop_words

    best_index = 0
    best_score = float("-inf")

    for index, chunk in enumerate(chunks):
        chunk_terms = set(normalize_text(chunk).split())
        keyword_overlap = (
            len(question_terms & chunk_terms) / len(question_terms)
            if question_terms
            else 0.0
        )
        semantic_score = float(similarities[index].item())
        # Give a relevant Markdown heading extra weight.
        heading_match = 0.0
        heading = chunk.splitlines()[0].strip()

        if re.match(r"^#{1,6}\s+", heading):
            heading_terms = set(
                normalize_text(re.sub(r"^#{1,6}\s+", "", heading)).split()
            )
            heading_match = (
                len(question_terms & heading_terms) / len(question_terms)
                if question_terms
                else 0.0
            )

        combined_score = (
            0.60 * semantic_score
            + 0.20 * keyword_overlap
            + 0.20 * heading_match
        )

        if combined_score > best_score:
            best_score = combined_score
            best_index = index

    return chunks[best_index]


def _make_answer_candidates(raw_section: str) -> list[str]:
    """Build sentence, paragraph, list, and whole-section answer candidates."""
    raw_section = raw_section.strip()
    if not raw_section:
        return []

    # Split before normalizing so sentence punctuation and line breaks survive.
    raw_sentences = re.split(
        r"(?<=[.!?])\s+|(?:\r?\n)+",
        raw_section,
    )
    sentences: list[str] = []

    for sentence in raw_sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # Remove Markdown headings and introductory labels such as
        # "If a video fails:"; their details are evaluated in following lines.
        if re.match(r"^#{1,6}\s+", sentence) or sentence.endswith(":"):
            continue

        sentence = re.sub(r"^\s*[-*•]\s*", "", sentence)
        sentence = re.sub(r"^\s*\d+[.)]\s*", "", sentence)
        sentence = normalize_text(sentence)
        if sentence:
            sentences.append(sentence)

    # Evaluate ordered instructions as one answer as well as individually.
    list_items: list[str] = []
    for line in raw_section.splitlines():
        line = line.strip()
        if re.match(r"^\s*\d+[.)]\s+", line):
            item = re.sub(r"^\s*\d+[.)]\s+", "", line)
            item = normalize_text(item)
            if item:
                list_items.append(item)

    candidates = list(sentences)

    if list_items:
        candidates.append(" ".join(list_items))

    # Adjacent sentence windows capture answers that need several details.
    # Use up to five sentences to cover common multi-step troubleshooting answers.
    max_window = min(5, len(sentences))
    for window_size in range(2, max_window + 1):
        for start in range(len(sentences) - window_size + 1):
            combined = " ".join(sentences[start : start + window_size])
            if combined:
                candidates.append(combined)

    # The full section is important when the expected answer spans several lines.
    normalized_section = normalize_text(raw_section)
    if normalized_section:
        candidates.append(normalized_section)

    # Preserve order and remove duplicates/empty strings.
    return list(dict.fromkeys(candidate for candidate in candidates if candidate))


def _failed_result(
    question: str,
    reason: str,
) -> dict[str, Any]:
    return {
        "question": question,
        "passed": False,
        "reason": reason,
    }


def check_document_quality(
    file_path: str,
    test_file: str | Path = TEST_FILE,
    debug: bool = False,
) -> dict[str, Any]:
    """Evaluate a candidate document against its configured QA tests.

    Returns a dictionary containing passed/total/score/failed_questions,
    quality_passed, and per-question results.
    """
    test_path = Path(test_file)
    if not test_path.is_file():
        raise FileNotFoundError(
            f"Quality test file not found: {test_path.resolve()}"
        )

    with test_path.open("r", encoding="utf-8-sig") as file:
        config = json.load(file)

    if not isinstance(config, dict):
        raise ValueError("Quality-test file must contain a JSON object.")

    if not config.get("baseline_approved", False):
        raise ValueError("Quality-test baseline is not approved.")

    test_cases = config.get("tests", [])
    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError("Quality test file contains no test cases.")

    for index, test in enumerate(test_cases, start=1):
        if not isinstance(test, dict):
            raise ValueError(f"Test case {index} must be a JSON object.")
        if not isinstance(test.get("question"), str) or not test["question"].strip():
            raise ValueError(f"Test case {index} is missing a valid question.")
        if (
            not isinstance(test.get("expected_answer"), str)
            or not test["expected_answer"].strip()
        ):
            raise ValueError(
                f"Test case {index} is missing a valid expected_answer."
            )

    document_path = Path(file_path)
    if not document_path.is_file():
        raise FileNotFoundError(
            f"Candidate document not found: {document_path.resolve()}"
        )

    document_text = extract_text(str(document_path))
    masked_result = mask_sensitive_data(document_text)

    # Support the project's current {"masked_text": "..."} return format.
    if isinstance(masked_result, dict):
        document_text = masked_result.get("masked_text", "")
    elif isinstance(masked_result, str):
        document_text = masked_result
    else:
        raise TypeError(
            "mask_sensitive_data must return text or a dict containing 'masked_text'."
        )

    document_text = str(document_text).lstrip("\ufeff").strip()
    if debug:
        print("QUALITY TEST FILE:", test_path.resolve())
        print("CANDIDATE DOCUMENT:", document_path.resolve())

    if not document_text:
        failed_questions = [test["question"] for test in test_cases]
        results = [
            _failed_result(question, "Candidate document is empty.")
            for question in failed_questions
        ]
        return {
            "passed": 0,
            "total": len(test_cases),
            "score": 0.0,
            "failed_questions": failed_questions,
            "quality_passed": False,
            "results": results,
        }

    chunks = split_document_into_chunks(document_text)
    if not chunks:
        failed_questions = [test["question"] for test in test_cases]
        results = [
            _failed_result(question, "No readable document sections were found.")
            for question in failed_questions
        ]
        return {
            "passed": 0,
            "total": len(test_cases),
            "score": 0.0,
            "failed_questions": failed_questions,
            "quality_passed": False,
            "results": results,
        }

    # Encode document sections once and reuse them for each question.
    chunk_embeddings = model.encode(chunks, convert_to_tensor=True)

    excluded_terms = {
        "about", "after", "also", "available", "being", "could", "does",
        "from", "have", "into", "other", "should", "their", "there",
        "these", "through", "under", "using", "where", "which", "while",
        "would", "your", "approved", "processed", "within", "contact",
        "customer", "support", "product", "request", "team", "section",
        "please", "learners", "members", "learnsphere",
    }

    passed = 0
    failed_questions: list[str] = []
    results: list[dict[str, Any]] = []

    for test in test_cases:
        question = test["question"].strip()
        expected_answer = test["expected_answer"].strip()
        normalized_answer = normalize_text(expected_answer)

        best_chunk = select_best_section(
            question,
            chunks,
            chunk_embeddings=chunk_embeddings,
        )
        normalized_section = normalize_text(best_chunk)

        # Remove the exact question text from the section when it is present.
        answer_section = normalized_section
        normalized_question = normalize_text(question)
        if normalized_question and normalized_question in normalized_section:
            answer_section = normalized_section.replace(
                normalized_question, " ", 1
            ).strip()

        # Expected numeric facts must appear in the selected section.
        # This helps reject candidates that change hours, durations, amounts, etc.
        expected_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", expected_answer)
        candidate_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", answer_section)
        missing_numbers = [
            number for number in expected_numbers if number not in candidate_numbers
        ]

        if missing_numbers:
            failed_questions.append(question)
            results.append({
                **_failed_result(
                    question,
                    "Expected numeric facts were not found: "
                    + ", ".join(missing_numbers),
                ),
                "missing_numbers": missing_numbers,
            })
            if debug:
                print("\nDEBUG QUESTION:", question)
                print("DEBUG SELECTED SECTION:", best_chunk)
                print("DEBUG MISSING NUMBERS:", missing_numbers)
                print("DEBUG PASSED: False")
            continue

        # Exact expected-answer text is a strong pass once numeric facts pass.
        if normalized_answer and normalized_answer in normalized_section:
            passed += 1
            results.append({
                "question": question,
                "passed": True,
                "reason": "Exact answer match.",
                "similarity": 1.0,
                "term_coverage": 1.0,
            })
            if debug:
                print("\nDEBUG QUESTION:", question)
                print("DEBUG SELECTED SECTION:", best_chunk)
                print("DEBUG EXPECTED ANSWER:", expected_answer)
                print("DEBUG CANDIDATE ANSWER:", normalized_answer)
                print("DEBUG SIMILARITY: 1.0")
                print("DEBUG TERM COVERAGE: 1.0")
                print("DEBUG PASSED: True")
            continue

        candidates = _make_answer_candidates(best_chunk)
        if not candidates:
            candidates = [normalized_section] if normalized_section else []

        if not candidates:
            failed_questions.append(question)
            results.append(
                _failed_result(question, "No answer candidates could be generated.")
            )
            continue

        answer_embedding = model.encode(
            expected_answer,
            convert_to_tensor=True,
        )
        candidate_embeddings = model.encode(
            candidates,
            convert_to_tensor=True,
        )
        similarities = util.cos_sim(
            answer_embedding,
            candidate_embeddings,
        )[0]

        expected_words = set(normalized_answer.split())
        important_terms = {
            word
            for word in expected_words
            if len(word) >= 5 and word not in excluded_terms
        }

        candidate_results: list[dict[str, Any]] = []
        for index, candidate in enumerate(candidates):
            candidate_words = set(candidate.split())
            coverage = (
                len(important_terms & candidate_words) / len(important_terms)
                if important_terms
                else 1.0
            )
            similarity = float(similarities[index].item())
            candidate_results.append({
                "text": candidate,
                "similarity": similarity,
                "coverage": coverage,
            })

        # A candidate must satisfy both checks to pass. Among eligible candidates,
        # choose the one with the highest semantic similarity.
        eligible = [
            item
            for item in candidate_results
            if item["similarity"] >= SIMILARITY_THRESHOLD
            and item["coverage"] >= MIN_TERM_COVERAGE
        ]

        if eligible:
            best_result = max(eligible, key=lambda item: item["similarity"])
        else:
            # Keep the closest semantic candidate for actionable diagnostics.
            best_result = max(
                candidate_results,
                key=lambda item: (
                    item["similarity"] * 0.7 + item["coverage"] * 0.3
                ),
            )

        candidate_answer = best_result["text"]
        answer_similarity = best_result["similarity"]
        term_coverage = best_result["coverage"]

        # Normal acceptance: both existing thresholds must pass.
        standard_pass = (
            answer_similarity >= SIMILARITY_THRESHOLD
            and term_coverage >= MIN_TERM_COVERAGE
        )

        # Conservative fallback for cases where the answer contains nearly
        # all expected terms but the embedding model underestimates similarity.
        heading = best_chunk.splitlines()[0].strip()
        heading_terms = set(
            normalize_text(re.sub(r"^#{1,6}\s+", "", heading)).split()
        )
        question_terms = set(normalize_text(question).split())

        stop_words = {
            "how", "what", "when", "where", "why", "who", "should",
            "can", "could", "would", "the", "a", "an", "is", "are",
            "do", "does", "to", "for", "in", "on", "of", "and",
            "or", "it", "be", "i", "my", "me", "we", "our",
            "you", "your", "if",
        }

        meaningful_question_terms = question_terms - stop_words
        heading_overlap = (
            len(meaningful_question_terms & heading_terms)
            / len(meaningful_question_terms)
            if meaningful_question_terms
            else 0.0
        )

        conservative_fallback = (
            answer_similarity >= 0.55
            and term_coverage >= 0.90
            and heading_overlap >= 0.30
        )

        answer_passed = standard_pass or conservative_fallback

        if answer_passed:
            passed += 1
        else:
            failed_questions.append(question)

        results.append({
            "question": question,
            "passed": answer_passed,
            "similarity": round(answer_similarity, 4),
            "term_coverage": round(term_coverage, 4),
            "reason": (
                "Semantic similarity and term coverage passed."
                if answer_passed
                else "Semantic similarity or important-term coverage was below threshold."
            ),
        })

        if debug:
            print("\nDEBUG QUESTION:", question)
            print("DEBUG SELECTED SECTION:", best_chunk)
            print("DEBUG EXPECTED ANSWER:", expected_answer)
            print("DEBUG CANDIDATE ANSWER:", candidate_answer)
            print("DEBUG SIMILARITY:", round(answer_similarity, 4))
            print("DEBUG TERM COVERAGE:", round(term_coverage, 4))
            print("DEBUG THRESHOLD:", SIMILARITY_THRESHOLD)
            print("DEBUG MIN TERM COVERAGE:", MIN_TERM_COVERAGE)
            print("DEBUG PASSED:", answer_passed)

    total = len(test_cases)
    score = passed / total if total else 0.0

    return {
        "passed": passed,
        "total": total,
        "score": score,
        "failed_questions": failed_questions,
        "quality_passed": total > 0 and passed == total,
        "results": results,
    }
