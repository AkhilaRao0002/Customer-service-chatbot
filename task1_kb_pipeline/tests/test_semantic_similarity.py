
import pytest
from sentence_transformers import SentenceTransformer, util


@pytest.fixture(scope="module")
def similarity_model():
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def calculate_similarity(model, answer_a, answer_b):
    embeddings = model.encode(
        [answer_a, answer_b],
        convert_to_tensor=True,
    )
    return util.cos_sim(embeddings[0], embeddings[1]).item()


def test_paraphrased_answer_has_high_similarity(similarity_model):
    kb_answer = (
        "You can contact our support team through the help section "
        "on our website."
    )
    paraphrased_answer = (
        "Visit our website's Help section to get in touch with "
        "customer support."
    )

    similarity = calculate_similarity(
        similarity_model, kb_answer, paraphrased_answer
    )

    print(f"Paraphrase similarity: {similarity:.3f}")
    assert similarity >= 0.60


def test_unrelated_answer_has_lower_similarity(similarity_model):
    kb_answer = (
        "You can contact our support team through the help section "
        "on our website."
    )
    unrelated_answer = (
        "Approved refunds are processed within 5 to 7 business days."
    )

    similarity = calculate_similarity(
        similarity_model, kb_answer, unrelated_answer
    )

    print(f"Unrelated similarity: {similarity:.3f}")
    assert similarity < 0.60


def test_extra_claim_is_not_assumed_correct(similarity_model):
    kb_answer = (
        "You can contact our support team through the help section "
        "on our website."
    )
    answer_with_extra_claim = (
        "Visit our website's Help section to get in touch with "
        "customer support. Our team is available 24/7."
    )

    similarity = calculate_similarity(
        similarity_model, kb_answer, answer_with_extra_claim
    )

    print(f"Answer with extra claim similarity: {similarity:.3f}")

    # Similarity alone cannot verify factual correctness.
    # This test checks that the model returns a valid score.
    assert -1.0 <= similarity <= 1.0
