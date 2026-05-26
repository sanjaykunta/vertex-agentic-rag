from __future__ import annotations

import logging
from typing import Literal, TypedDict

from langgraph.graph import END, StateGraph

from app.config import Settings
from app.models import AgentRequest, AgentResponse, AgentStep, AskResponse, EvalCase
from app.retrieval import Chunk, retrieve
from app.storage import ArtifactStore
from app.vertex_client import LlmClient

logger = logging.getLogger(__name__)


AgentIntent = Literal[
    "answer_question",
    "summarize_corpus",
    "explain_citations",
    "run_evaluation",
    "list_sources",
]


class AgentGraphState(TypedDict, total=False):
    request: AgentRequest
    intent: AgentIntent
    decision_trace: list[AgentStep]
    response: AgentResponse


class RagAgent:
    def __init__(self, store: ArtifactStore, llm: LlmClient, settings: Settings):
        self.store = store
        self.llm = llm
        self.settings = settings
        self.graph = self._build_graph()

    def answer(self, question: str) -> AskResponse:
        trace, documents, chunks, answer = self._answer_with_trace(question)
        citations = [chunk.citation for chunk in chunks]

        logger.info(
            "agent_answered",
            extra={
                "extra": {
                    "question_length": len(question),
                    "documents": len(documents),
                    "chunks": len(chunks),
                    "citations": citations,
                }
            },
        )
        return AskResponse(
            answer=answer,
            citations=citations,
            tool_trace=trace,
            model=self.settings.vertex_model if self.settings.vertex_enabled else "local-fallback",
        )

    def run(self, request: AgentRequest) -> AgentResponse:
        state = self.graph.invoke({"request": request})
        return state["response"]

    def _build_graph(self):
        graph = StateGraph(AgentGraphState)
        graph.add_node("route", self._route_node)
        graph.add_node("answer_question", self._answer_question_node)
        graph.add_node("summarize_corpus", self._summarize_corpus_node)
        graph.add_node("explain_citations", self._explain_citations_node)
        graph.add_node("run_evaluation", self._run_evaluation_node)
        graph.add_node("list_sources", self._list_sources_node)

        graph.set_entry_point("route")
        graph.add_conditional_edges(
            "route",
            self._select_next_node,
            {
                "answer_question": "answer_question",
                "summarize_corpus": "summarize_corpus",
                "explain_citations": "explain_citations",
                "run_evaluation": "run_evaluation",
                "list_sources": "list_sources",
            },
        )
        graph.add_edge("answer_question", END)
        graph.add_edge("summarize_corpus", END)
        graph.add_edge("explain_citations", END)
        graph.add_edge("run_evaluation", END)
        graph.add_edge("list_sources", END)
        return graph.compile()

    def _answer_with_trace(self, question: str) -> tuple[list[str], list[object], list[Chunk], str]:
        trace = ["load_documents"]
        documents = self.store.list_documents()

        trace.append("retrieve_relevant_chunks")
        chunks = retrieve(question, documents, limit=self.settings.max_context_chunks)

        trace.append("generate_grounded_answer")
        answer = self.llm.answer(question, chunks)
        return trace, documents, chunks, answer

    def _route_node(self, state: AgentGraphState) -> AgentGraphState:
        request = state["request"]
        instruction = request.instruction.strip()
        text = instruction.lower()
        trace = [AgentStep(step="inspect_instruction", detail="Read the request and selected an action.")]

        if request.evaluation_cases or any(term in text for term in ("evaluate", "evaluation", "score", "quality")):
            intent = "run_evaluation"
        elif any(term in text for term in ("summarize", "summary", "overview", "brief")):
            intent = "summarize_corpus"
        elif any(term in text for term in ("citation", "source", "sources", "where did", "evidence")):
            intent = "explain_citations" if "citation" in text or "evidence" in text else "list_sources"
        else:
            intent = "answer_question"

        trace.append(AgentStep(step="select_tool", detail=f"Selected `{intent}` based on request intent."))
        return {"intent": intent, "decision_trace": trace}

    def _select_next_node(self, state: AgentGraphState) -> AgentIntent:
        return state["intent"]

    def _answer_question_node(self, state: AgentGraphState) -> AgentGraphState:
        return {"response": self._with_decision_trace(self._tool_answer_question(state["request"]), state)}

    def _summarize_corpus_node(self, state: AgentGraphState) -> AgentGraphState:
        return {"response": self._with_decision_trace(self._tool_summarize_corpus(state["request"]), state)}

    def _explain_citations_node(self, state: AgentGraphState) -> AgentGraphState:
        return {"response": self._with_decision_trace(self._tool_explain_citations(state["request"]), state)}

    def _run_evaluation_node(self, state: AgentGraphState) -> AgentGraphState:
        return {"response": self._with_decision_trace(self._tool_run_evaluation(state["request"]), state)}

    def _list_sources_node(self, state: AgentGraphState) -> AgentGraphState:
        return {"response": self._with_decision_trace(self._tool_list_sources(state["request"]), state)}

    def _with_decision_trace(self, response: AgentResponse, state: AgentGraphState) -> AgentResponse:
        response.decision_trace = state.get("decision_trace", []) + response.decision_trace
        return response

    def _tool_answer_question(self, request: AgentRequest) -> AgentResponse:
        trace, _, chunks, answer = self._answer_with_trace(request.instruction)
        return AgentResponse(
            intent="answer_question",
            answer=answer,
            citations=[chunk.citation for chunk in chunks],
            tool_trace=trace,
            model=self._model_name(),
        )

    def _tool_summarize_corpus(self, request: AgentRequest) -> AgentResponse:
        documents = self.store.list_documents()
        chunks = [
            Chunk(document.document_id, document.title, document.text[:1200], 1.0)
            for document in documents[: self.settings.max_context_chunks]
        ]
        answer = self.llm.answer(
            "Summarize the available source material, focusing on system capabilities and cloud services.",
            chunks,
        )
        return AgentResponse(
            intent="summarize_corpus",
            answer=answer,
            citations=[chunk.citation for chunk in chunks],
            tool_trace=["load_documents", "summarize_corpus"],
            model=self._model_name(),
            artifacts={"document_count": len(documents)},
        )

    def _tool_explain_citations(self, request: AgentRequest) -> AgentResponse:
        trace, _, chunks, answer = self._answer_with_trace(request.instruction)
        citation_lines = [
            f"{index + 1}. {chunk.citation}: relevance score {chunk.score:.3f}"
            for index, chunk in enumerate(chunks)
        ]
        if citation_lines:
            answer = f"{answer}\n\nCitation rationale:\n" + "\n".join(citation_lines)
        return AgentResponse(
            intent="explain_citations",
            answer=answer,
            citations=[chunk.citation for chunk in chunks],
            tool_trace=trace + ["explain_citation_rationale"],
            model=self._model_name(),
        )

    def _tool_run_evaluation(self, request: AgentRequest) -> AgentResponse:
        from app.evaluation import evaluate

        cases = request.evaluation_cases or [
            EvalCase(
                id="agent-default",
                question="Which cloud services support this system?",
                expected_terms=["Cloud Storage", "Cloud Run", "Vertex AI"],
            )
        ]
        summary = evaluate(self, cases)
        artifact_uri = self.store.put_evaluation(
            name=summary.evaluated_at.strftime("%Y%m%d-%H%M%S-agent"),
            payload=summary.model_dump_json(indent=2),
        )
        return AgentResponse(
            intent="run_evaluation",
            answer=f"Evaluation completed with average score {summary.average_score}.",
            tool_trace=["prepare_evaluation_cases", "run_quality_evaluation", "store_evaluation_artifact"],
            model=self._model_name(),
            artifacts={
                "average_score": summary.average_score,
                "case_count": len(summary.cases),
                "artifact_uri": artifact_uri,
            },
        )

    def _tool_list_sources(self, request: AgentRequest) -> AgentResponse:
        documents = self.store.list_documents()
        if not documents:
            answer = "No source documents are currently available."
        else:
            answer = "\n".join(
                f"- {document.title} ({document.document_id})" for document in documents
            )
        return AgentResponse(
            intent="list_sources",
            answer=answer,
            citations=[f"{document.title} ({document.document_id})" for document in documents],
            tool_trace=["load_documents", "list_sources"],
            model=self._model_name(),
            artifacts={"document_count": len(documents)},
        )

    def _model_name(self) -> str:
        return self.settings.vertex_model if self.settings.vertex_enabled else "local-fallback"
