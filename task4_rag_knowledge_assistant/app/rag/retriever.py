
from datetime import date
import re

from app.rag.document_loader import load_knowledge_documents
from app.rag.models import KnowledgeDocument, is_applicable_on
from app.security.access_control import UserContext, is_authorized



def _tokenize(text: str) -> set[str]:
    stop_words = {
        "a", "an", "and", "are", "as", "at", "be", "by",
        "can", "do", "for", "from", "how", "i", "in", "is",
        "it", "me", "my", "of", "on", "or", "the", "to",
        "what", "when", "where", "which", "with", "you", "your",
    }

    words = re.findall(r"[a-z0-9]+", text.lower())
    normalized = set()

    for word in words:
        if word in stop_words:
            continue

        # Normalize common plural forms.
        if len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 5 and word.endswith("es"):
            word = word[:-2]
        elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
            word = word[:-1]

        # Normalize common verb forms.
        if len(word) > 5 and word.endswith("ing"):
            word = word[:-3]

            # enrolling -> enroll, running -> run
            if (
                len(word) > 2
                and word[-1] == word[-2]
                and word[-1] != "l"
            ):
                word = word[:-1]

        elif len(word) > 4 and word.endswith("ed"):
            word = word[:-2]

        normalized.add(word)

    return normalized


def _expand_query_terms(question: str) -> set[str]:
    """Expand common customer wording into existing KB terminology."""
    terms = _tokenize(question)

    if terms & {"invoice", "receipt"}:
        terms.update({"billing", "payment", "transaction"})

    return terms


def _version_key(version: str) -> tuple[int, ...]:
    """Convert dotted versions such as 1.2.3 into comparable numbers."""
    parts = re.findall(r"\d+", version)
    return tuple(int(part) for part in parts) if parts else (0,)


def _latest_applicable_versions(
    documents: list[KnowledgeDocument],
) -> list[KnowledgeDocument]:
    """Keep the newest applicable version for each policy ID."""
    latest_by_policy = {}

    for document in documents:
        policy_id = (
            document.metadata.policy_id
            or document.metadata.document_id
        )
        current = latest_by_policy.get(policy_id)

        if current is None:
            latest_by_policy[policy_id] = document
            continue

        candidate_key = (
            document.metadata.effective_date,
            _version_key(document.metadata.version),
        )
        current_key = (
            current.metadata.effective_date,
            _version_key(current.metadata.version),
        )

        if candidate_key > current_key:
            latest_by_policy[policy_id] = document

    return list(latest_by_policy.values())




def _split_sections(content: str) -> list[tuple[str, str]]:
    """Split Markdown and plain-text documents into titled sections."""
    sections = []
    current_title = "General"
    current_lines = []

    def save_section():
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((current_title, body))

    for line in content.splitlines():
        stripped = line.strip()

        if not stripped:
            current_lines.append(line)
            continue

        # Support headings wrapped in bold Markdown markers.
        heading_text = stripped
        if (
            heading_text.startswith("**")
            and heading_text.endswith("**")
            and len(heading_text) > 4
        ):
            heading_text = heading_text[2:-2].strip()

        markdown_heading = re.match(
            r"^#{1,6}\s+(.+?)\s*#*$",
            heading_text,
        )

        plain_heading = (
            len(heading_text) <= 80
            and len(heading_text.split()) <= 8
            and not heading_text.endswith((".", "!", "?", ":", ";", ","))
            and not re.match(r"^[-*•\d]\s", heading_text)
            and not re.search(r"[.!?]\s", heading_text)
        )

        is_heading = bool(markdown_heading) or plain_heading

        if is_heading:
            save_section()
            current_title = (
                markdown_heading.group(1).strip()
                if markdown_heading
                else heading_text
            )
            current_lines = []
        else:
            current_lines.append(line)

    save_section()
    return sections


def retrieve_documents(
    question: str,
    user: UserContext,
    reference_date: date | None = None,
    documents: list[KnowledgeDocument] | None = None,
    top_k: int = 4,
) -> list[KnowledgeDocument]:
    """Retrieve relevant authorized documents, prioritizing relevant sections."""
    if not isinstance(question, str) or not question.strip() or top_k < 1:
        return []

    selected_date = reference_date or date.today()
    available = (
        documents if documents is not None else load_knowledge_documents()
    )

    date_applicable = [
        doc for doc in available
        if is_applicable_on(doc.metadata, selected_date)
    ]
    latest_versions = _latest_applicable_versions(date_applicable)

    eligible = [
        doc for doc in latest_versions
        if is_authorized(user, doc.metadata)
    ]

    question_terms = _expand_query_terms(question)
    if not question_terms:
        return []

    ranked = []

    for document in eligible:
        filename = document.metadata.filename.lower()
        sections = _split_sections(document.content)

        # Rank sections individually, so unrelated sections from the same
        # document do not automatically become part of the answer context.
        for title, body in sections:
            section_terms = _tokenize(title + " " + body)
            overlap = question_terms & section_terms

            if not overlap:
                continue

            score = len(overlap) / len(question_terms)

            # Give section headings more importance than matching body text.
            title_terms = _tokenize(title)
            score += 1.0 * (
                len(question_terms & title_terms) / len(question_terms)
            )

            # Keep a small filename bonus for document-level relevance.
            if any(term in filename for term in question_terms):
                score += 0.1

            ranked.append((score, document, title, body))

    if not ranked:
        return []

    ranked.sort(
        key=lambda item: (
            item[0],
            item[1].metadata.effective_date,
            _version_key(item[1].metadata.version),
        ),
        reverse=True,
    )

    # Prefer sections whose headings directly match the question.
    # If any heading matches the question's topic, prioritize those
    # instead of allowing loosely related sections into the evidence.
    # Keep the expanded query terms for heading and intent matching.


        # Prefer headings that match the actual task being asked about.
    normalized_question = set(question_terms)

    heading_matches = []

    for item in ranked:
        title_terms = _tokenize(item[2])
        specific_terms = title_terms - {"status", "check", "checking"}

        if specific_terms and specific_terms.issubset(normalized_question):
            heading_matches.append(item)

    # Payment-status questions should select the payment-status section.
    if "payment" in question_terms and "status" in question_terms:
        payment_status_sections = [
            item for item in ranked
            if "payment" in _tokenize(item[2])
            and "status" in _tokenize(item[2])
            and "refund" not in _tokenize(item[2])
        ]
        if payment_status_sections:
            heading_matches = payment_status_sections

    # Refund eligibility/request questions should select the refund-request section.
    refund_request_intent = (
        "refund" in question_terms
        and bool(question_terms & {"eligible", "eligibility", "get", "request", "claim"})
    )

    if refund_request_intent:
        refund_request_sections = [
            item for item in ranked
            if "refund" in _tokenize(item[2])
            and bool(_tokenize(item[2]) & {"request", "requesting"})
            and "status" not in _tokenize(item[2])
        ]
        if refund_request_sections:
            heading_matches = refund_request_sections

    # Invoice and receipt questions should use existing billing/payment
    # guidance rather than unrelated sections.
    invoice_intent = bool(question_terms & {"invoice", "receipt"})

    if invoice_intent:
        billing_sections = [
            item for item in ranked
            if _tokenize(item[2] + " " + item[3])
            & {"billing", "invoice", "receipt"}
        ]
        if billing_sections:
            heading_matches = billing_sections

    # "Join this course" normally means course enrollment,
    # unless the question explicitly asks about a live session.
    live_session_intent = bool(
        question_terms & {"live", "session", "class", "meeting", "lecture"}
    )
    course_join_intent = (
        bool(question_terms & {"join", "joining"})
        and "course" in question_terms
        and not live_session_intent
    )

    course_enrollment_sections = [
        item for item in ranked
        if "enroll" in item[2].lower() or "registr" in item[2].lower()
    ]

    print("\n--- SECTION RANKING DEBUG ---")
    for score, document, title, body in ranked:
        print(
            f"Document: {document.metadata.document_id} | "
            f"Section: {title} | Score: {score:.3f}"
        )
    print("--- END SECTION RANKING DEBUG ---\n")

    best_score = ranked[0][0]

    if invoice_intent and heading_matches:
        relevant = heading_matches
    elif course_join_intent and course_enrollment_sections:
        relevant = course_enrollment_sections
    else:
        relevant = [
            item for item in ranked
            if item[0] >= best_score * 0.50
        ]

        relevant.sort(
            key=lambda item: (
                item in heading_matches,
                item[0],
            ),
            reverse=True,
        )

    # Return all relevant sections, including multiple sections
    # from the same document.
    results = []

    for _, document, title, body in relevant:
        results.append(
            KnowledgeDocument(
                metadata=document.metadata,
                content=f"{title}\n{body}",
                source_path=document.source_path,
            )
        )

        if len(results) >= top_k:
            break

    print("\n--- RETRIEVED EVIDENCE DEBUG ---")
    for doc in results:
        print(f"\nDocument: {doc.metadata.document_id}")
        print(doc.content)
    print("--- END RETRIEVED EVIDENCE DEBUG ---\n")

    return results


def format_sources(documents: list[KnowledgeDocument]) -> list[dict]:
    """Return citation metadata for retrieved documents."""
    return [
        {
            "document_id": doc.metadata.document_id,
            "policy_id": doc.metadata.policy_id or doc.metadata.document_id,
            "filename": doc.metadata.filename,
            "version": doc.metadata.version,
            "product": doc.metadata.product,
            "region": doc.metadata.region,
            "effective_date": doc.metadata.effective_date.isoformat(),
            "expiry_date": (
                doc.metadata.expiry_date.isoformat()
                if doc.metadata.expiry_date else None
            ),
        }
        for doc in documents
    ]
