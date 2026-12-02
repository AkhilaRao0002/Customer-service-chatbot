
from datetime import date
from typing import Literal
import os

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.rag.answer_generator import answer_question
from app.security.access_control import UserContext


router = APIRouter(prefix="/chat", tags=["Knowledge Assistant"])


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    retrieval_question: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
    reference_date: date | None = None


class SourceResponse(BaseModel):
    document_id: str
    policy_id: str
    filename: str
    version: str
    product: str
    region: str
    effective_date: str
    expiry_date: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]
    status: Literal[
        "answered",
        "insufficient_evidence",
        "invalid_question",
        "generation_error",
        "blocked_prompt_injection",
    ]


def get_user_context() -> UserContext:
    """
    Local demo identity and permissions.
    Permissions come from server configuration, never from chat input.
    Add real authentication before exposing this API publicly.
    """
    return UserContext(
        user_id="demo-user",
        region=os.getenv("KB_USER_REGION", "IN"),
        allowed_products=frozenset(
            item.strip()
            for item in os.getenv(
                "KB_ALLOWED_PRODUCTS", "LearnSphere"
            ).split(",")
            if item.strip()
        ),
        access_level=os.getenv(
            "KB_USER_ACCESS_LEVEL", "public"
        ).lower(),
    )


@router.post("/ask", response_model=ChatResponse)
def ask_question(request: ChatRequest):
    user = get_user_context()

    result = answer_question(
    question=request.question,
    user=user,
    reference_date=request.reference_date,
    retrieval_question=request.retrieval_question,
)

    return result
