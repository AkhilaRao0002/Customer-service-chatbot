
import os
import requests

try:
    from .langchain_helper import search_faq
except ImportError:
    from langchain_helper import search_faq

RAG_API_URL = os.getenv(
    "RAG_API_URL",
    "http://127.0.0.1:8000/chat/ask",
)

FAQ_MAX_DISTANCE = float(
    os.getenv("FAQ_MAX_DISTANCE", "0.90")
)

BLOCKED_STATUSES = {
    "blocked_prompt_injection",
    "blocked_restricted_document_request",
    "invalid_question",
}


def get_knowledge_answer(
    question: str,
    reference_date: str | None = None,
    retrieval_question: str | None = None,
) -> dict:
    """Search RAG and original FAQ sources safely."""

    if not question or not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": [],
            "status": "invalid_question",
            "knowledge_source": None,
        }

    payload = {"question": question.strip()}

    if retrieval_question and retrieval_question.strip():
        payload["retrieval_question"] = retrieval_question.strip()
    if reference_date:
        payload["reference_date"] = reference_date

    rag_result = None
    rag_error = None

    try:

        response = requests.post(
            RAG_API_URL,
            json=payload,
            timeout=300,
        )
        response.raise_for_status()
        rag_result = response.json()

    except requests.exceptions.RequestException as exc:
        rag_error = str(exc)


    except Exception as exc:
        rag_error = str(exc)

    # Never bypass a RAG security restriction.
    if rag_result:
        rag_status = rag_result.get("status", "unknown")

        if rag_status in BLOCKED_STATUSES:
            return {
                "answer": rag_result.get(
                    "answer",
                    "I can't help with that request.",
                ),
                "sources": [],
                "status": rag_status,
                "knowledge_source": "RAG",
            }

        if rag_status == "answered" and rag_result.get("answer"):
            return {
                "answer": rag_result["answer"],
                "sources": rag_result.get("sources", []),
                "status": "answered",
                "knowledge_source": "RAG",
            }

    # Search the original FAQ database when RAG has no answer.
    faq_error = None

    try:
        faq_query = (
            retrieval_question.strip()
            if retrieval_question and retrieval_question.strip()
            else question
        )

        faq_matches = search_faq(faq_query, k=3)
    except Exception as exc:
        faq_matches = []
        faq_error = str(exc)

    relevant_faqs = [
        item for item in faq_matches
        if item["distance"] <= FAQ_MAX_DISTANCE
    ]

    if relevant_faqs:
        best_match = relevant_faqs[0]

        return {
            "answer": best_match["answer"],
            "sources": [
                {
                    "filename": "dataset.csv",
                    "source": best_match["source"],
                    "question": best_match["question"],
                }
            ],
            "status": "answered",
            "knowledge_source": "FAISS FAQ",
        }

    if rag_error and faq_error:
        return {
            "answer": (
                "I'm temporarily unable to access the knowledge "
                "sources. Please try again shortly."
            ),
            "sources": [],
            "status": "service_error",
            "knowledge_source": None,
        }

    return {
        "answer": (
            "I couldn't find enough verified information to "
            "answer that question. Could you clarify what you "
            "need help with?"
        ),
        "sources": [],
        "status": "insufficient_evidence",
        "knowledge_source": None,
    }
