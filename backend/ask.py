"""Answers to typed questions.

Phase 4 adds the real answers. For now every question gets the same friendly
reply. The question is untrusted text. It is checked, never logged and never kept.
"""

from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints

from backend.rules import DEFAULT_LIMIT, MAX_LIMIT, MIN_LIMIT

MAX_QUESTION = 300

router = APIRouter()


class Question(BaseModel):
    question: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION),
    ]
    limit: float = Field(
        DEFAULT_LIMIT, ge=MIN_LIMIT, le=MAX_LIMIT, strict=True, allow_inf_nan=False
    )
    unit: Literal["mph", "kmh", "ms"] = "mph"


def not_understood():
    return {
        "understood": False,
        "topic": None,
        "place": None,
        "date": None,
        "answer": "Sorry, we did not understand that.",
        "reason": "Try one of these questions.",
        "values": {},
        "confidence": None,
        "note": None,
        "suggestions": [
            "Can we work at Hornsea tomorrow?",
            "How much wind power will the UK make tomorrow?",
            "Is a storm coming?",
        ],
    }


@router.post("/api/ask")
def ask(question: Question):
    return not_understood()
