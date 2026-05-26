from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException

from app.agent import RagAgent
from app.config import get_settings
from app.evaluation import evaluate
from app.logging_config import configure_logging
from app.models import (
    AgentRequest,
    AgentResponse,
    AskRequest,
    AskResponse,
    DocumentIn,
    DocumentOut,
    EvalCase,
    EvalSummary,
)
from app.storage import ArtifactStore
from app.vertex_client import build_llm_client

settings = get_settings()
configure_logging(settings)
store = ArtifactStore(settings)
llm = build_llm_client(settings)
agent = RagAgent(store=store, llm=llm, settings=settings)

app = FastAPI(
    title="Vertex Agentic RAG",
    description="LangGraph-backed agentic RAG service using Vertex AI Gemini, Cloud Storage, Cloud Run, and evaluation.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": settings.vertex_model}


@app.post("/documents", response_model=DocumentOut)
def create_document(document: DocumentIn) -> DocumentOut:
    return store.put_document(document)


@app.get("/documents", response_model=list[DocumentIn])
def list_documents() -> list[DocumentIn]:
    return store.list_documents()


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be blank.")
    return agent.answer(request.question)


@app.post("/agent", response_model=AgentResponse)
def run_agent(request: AgentRequest) -> AgentResponse:
    if not request.instruction.strip():
        raise HTTPException(status_code=400, detail="Instruction cannot be blank.")
    return agent.run(request)


@app.post("/evaluate", response_model=EvalSummary)
def run_evaluation(cases: Optional[list[EvalCase]] = None) -> EvalSummary:
    if cases is None:
        path = Path("eval_data/golden.json")
        if not path.exists():
            raise HTTPException(status_code=404, detail="No evaluation cases supplied.")
        cases = [EvalCase.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]

    summary = evaluate(agent, cases)
    store.put_evaluation(
        name=summary.evaluated_at.strftime("%Y%m%d-%H%M%S"),
        payload=summary.model_dump_json(indent=2),
    )
    return summary
