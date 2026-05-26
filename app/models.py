from __future__ import annotations

from datetime import datetime
from typing import Any
from typing import Literal, Optional

from pydantic import BaseModel, Field


class DocumentIn(BaseModel):
    document_id: str = Field(..., examples=["benefits-handbook"])
    title: str
    text: str = Field(..., min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentOut(BaseModel):
    document_id: str
    title: str
    bytes_stored: int
    stored_at: datetime
    storage_uri: str


class AskRequest(BaseModel):
    question: str = Field(..., examples=["What is the refund policy?"])
    session_id: Optional[str] = None


class AskResponse(BaseModel):
    answer: str
    citations: list[str]
    tool_trace: list[str]
    model: str


class AgentRequest(BaseModel):
    instruction: str = Field(..., examples=["Summarize the available source material."])
    session_id: Optional[str] = None
    evaluation_cases: Optional[list["EvalCase"]] = None


class AgentStep(BaseModel):
    step: str
    detail: str


class AgentResponse(BaseModel):
    intent: Literal[
        "answer_question",
        "summarize_corpus",
        "explain_citations",
        "run_evaluation",
        "list_sources",
    ]
    answer: str
    citations: list[str] = Field(default_factory=list)
    tool_trace: list[str] = Field(default_factory=list)
    decision_trace: list[AgentStep] = Field(default_factory=list)
    artifacts: dict[str, Any] = Field(default_factory=dict)
    model: str


class EvalCase(BaseModel):
    id: str
    question: str
    expected_terms: list[str] = Field(default_factory=list)
    reference_answer: Optional[str] = None


class EvalResult(BaseModel):
    id: str
    question: str
    answer: str
    expected_terms: list[str]
    matched_terms: list[str]
    score: float


class EvalSummary(BaseModel):
    evaluated_at: datetime
    cases: list[EvalResult]
    average_score: float
