from app.agent import RagAgent
from app.config import Settings
from app.models import AgentRequest, DocumentIn, EvalCase
from app.storage import ArtifactStore
from app.vertex_client import LocalHeuristicClient


def build_agent(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    store = ArtifactStore(settings)
    store.put_document(
        DocumentIn(
            document_id="system",
            title="System",
            text=(
                "The service uses Cloud Storage for artifacts, Cloud Run for the FastAPI "
                "container, and Vertex AI Gemini for grounded generation."
            ),
        )
    )
    return RagAgent(store=store, llm=LocalHeuristicClient(settings), settings=settings)


def test_agent_routes_question_to_rag_answer(tmp_path, monkeypatch):
    agent = build_agent(tmp_path, monkeypatch)

    response = agent.run(AgentRequest(instruction="Which cloud services does this system use?"))

    assert agent.graph is not None
    assert response.intent == "answer_question"
    assert "generate_grounded_answer" in response.tool_trace
    assert response.citations


def test_agent_routes_summary_request(tmp_path, monkeypatch):
    agent = build_agent(tmp_path, monkeypatch)

    response = agent.run(AgentRequest(instruction="Summarize the available source material."))

    assert response.intent == "summarize_corpus"
    assert response.artifacts["document_count"] == 1


def test_agent_routes_evaluation_request(tmp_path, monkeypatch):
    agent = build_agent(tmp_path, monkeypatch)

    response = agent.run(
        AgentRequest(
            instruction="Run an evaluation.",
            evaluation_cases=[
                EvalCase(
                    id="cloud",
                    question="Which cloud services does this system use?",
                    expected_terms=["Cloud Storage", "Cloud Run", "Vertex AI"],
                )
            ],
        )
    )

    assert response.intent == "run_evaluation"
    assert response.artifacts["average_score"] == 1.0
