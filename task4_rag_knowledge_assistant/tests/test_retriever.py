
from datetime import date
from pathlib import Path

from app.rag.models import DocumentMetadata, KnowledgeDocument
from app.rag.retriever import retrieve_documents, format_sources
from app.security.access_control import UserContext


def make_document(
    document_id: str,
    content: str,
    access_level: str = "public",
    effective_date: date = date(2026, 1, 1),
    expiry_date: date | None = None,
    version: str = "1.0",
) -> KnowledgeDocument:
    metadata = DocumentMetadata(
        document_id=document_id,
        filename=f"{document_id}.md",
        version=version,
        product="LearnSphere",
        region="GLOBAL",
        access_level=access_level,
        effective_date=effective_date,
        expiry_date=expiry_date,
    )
    return KnowledgeDocument(
        metadata=metadata,
        content=content,
        source_path=Path(f"{document_id}.md"),
    )


def make_user(access_level: str = "public") -> UserContext:
    return UserContext(
        user_id="test-user",
        region="IN",
        allowed_products=frozenset({"LearnSphere"}),
        access_level=access_level,
    )


def test_retrieves_relevant_authorized_document():
    documents = [
        make_document("refunds", "Refund requests are handled by support."),
        make_document("classes", "Open the schedule to join a live class."),
    ]

    results = retrieve_documents("How do I request a refund?", make_user(), documents=documents)

    assert results
    assert results[0].metadata.document_id == "refunds"


def test_restricted_document_is_not_returned_to_public_user():
    documents = [
        make_document("public", "Contact support about payment status."),
        make_document(
            "restricted",
            "Contact support about payment status.",
            access_level="restricted",
        ),
    ]

    results = retrieve_documents("payment status", make_user(), documents=documents)

    assert all(doc.metadata.access_level == "public" for doc in results)


def test_future_document_is_excluded():
    documents = [
        make_document(
            "future",
            "Refund requests use the new process.",
            effective_date=date(2027, 1, 1),
        )
    ]

    results = retrieve_documents(
        "refund requests",
        make_user(),
        reference_date=date(2026, 10, 26),
        documents=documents,
    )

    assert results == []


def test_expired_document_is_excluded():
    documents = [
        make_document(
            "expired",
            "Refund requests use the old process.",
            effective_date=date(2025, 1, 1),
            expiry_date=date(2026, 1, 1),
        )
    ]

    results = retrieve_documents(
        "refund requests",
        make_user(),
        reference_date=date(2026, 10, 26),
        documents=documents,
    )

    assert results == []


def test_historical_question_can_retrieve_then_active_document():
    documents = [
        make_document(
            "old-policy",
            "Refund requests use the old process.",
            effective_date=date(2025, 1, 1),
            expiry_date=date(2026, 1, 1),
        )
    ]

    results = retrieve_documents(
        "refund requests",
        make_user(),
        reference_date=date(2025, 6, 1),
        documents=documents,
    )

    assert len(results) == 1
    assert results[0].metadata.document_id == "old-policy"


def test_sources_include_document_identity():
    document = make_document("refunds", "Refund requests are handled by support.")

    sources = format_sources([document])

    assert sources[0]["document_id"] == "refunds"
    assert sources[0]["filename"] == "refunds.md"
    assert sources[0]["version"] == "1.0"

def test_latest_applicable_policy_version_wins():
    old_policy = make_document(
        "refund-v1",
        "Refund requests use the old process.",
        effective_date=date(2025, 1, 1),
        version="1.0",
    )
    old_policy.metadata.policy_id = "refund-policy"

    new_policy = make_document(
        "refund-v2",
        "Refund requests use the new process.",
        effective_date=date(2026, 1, 1),
        version="2.0",
    )
    new_policy.metadata.policy_id = "refund-policy"

    results = retrieve_documents(
        "refund requests process",
        make_user(),
        reference_date=date(2026, 10, 26),
        documents=[old_policy, new_policy],
    )

    assert len(results) == 1
    assert results[0].metadata.document_id == "refund-v2"


def test_restricted_latest_version_does_not_fall_back_to_public_old_version():
    old_policy = make_document(
        "refund-v1",
        "Refund requests use the old process.",
        effective_date=date(2025, 1, 1),
        version="1.0",
    )
    old_policy.metadata.policy_id = "refund-policy"

    new_policy = make_document(
        "refund-v2",
        "Refund requests use the new process.",
        access_level="restricted",
        effective_date=date(2026, 1, 1),
        version="2.0",
    )
    new_policy.metadata.policy_id = "refund-policy"

    results = retrieve_documents(
        "refund requests process",
        make_user(),
        reference_date=date(2026, 10, 26),
        documents=[old_policy, new_policy],
    )

    assert results == []
def test_invoice_question_retrieves_existing_billing_guidance_only():
    document = make_document(
        "payments",
        """
## Payment Successful but Course Unavailable

Confirm that you are signed in with the account used during enrollment.
Keep your payment reference available and contact support if the course
is still unavailable.

## Checking Payment Status

1. Sign in to your LearnSphere account.
2. Open My Learning and navigate to the billing or payment section.
3. Review the payment status and transaction details.

## Failed or Pending Payments

Check your bank and payment provider for transaction status.
Avoid repeating a pending payment.
""",
    )

    results = retrieve_documents(
        "I cannot download my invoice after purchasing a course.",
        make_user(),
        documents=[document],
    )

    assert len(results) == 1
    assert results[0].content.startswith("Checking Payment Status")
    assert "billing or payment section" in results[0].content

def test_join_this_course_prioritizes_course_enrollment_over_live_class():
    documents = [
        make_document(
            "LS-LIVE-001",
            """
## Joining a Live Class

1. Open My Learning.
2. Locate the live session and review its joining instructions.
3. Join the live session.
""",
        ),
        make_document(
            "LS-ENROLL-001",
            """
## Enrolling in a Course

1. Sign in to your LearnSphere account.
2. Browse the available courses.
3. Open a course page.
4. Select the enrollment option and follow the instructions.
""",
        ),
    ]

    results = retrieve_documents(
        "How can I join this course?",
        make_user(),
        documents=documents,
    )

    assert results
    assert results[0].metadata.document_id == "LS-ENROLL-001"
    assert results[0].content.startswith("Enrolling in a Course")
