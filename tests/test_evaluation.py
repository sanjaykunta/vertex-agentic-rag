from app.agent import RagAgent
from app.config import Settings
from app.evaluation import evaluate
from app.models import DocumentIn, EvalCase
from app.storage import ArtifactStore
from app.vertex_client import LocalHeuristicClient


def test_evaluation_scores_expected_terms(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    store = ArtifactStore(settings)
    store.put_document(
        DocumentIn(
            document_id="system",
            title="System",
            text="The service uses Vertex AI Gemini and deploys FastAPI to Cloud Run.",
        )
    )
    agent = RagAgent(store=store, llm=LocalHeuristicClient(settings), settings=settings)

    summary = evaluate(
        agent,
        [EvalCase(id="model", question="How does the service use Vertex Gemini?", expected_terms=["Vertex AI", "Gemini"])],
    )

    assert summary.average_score == 1.0
