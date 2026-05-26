from app.models import DocumentIn
from app.retrieval import retrieve


def test_retrieve_scores_relevant_document_first():
    docs = [
        DocumentIn(document_id="a", title="Cloud Run", text="FastAPI deploys to Cloud Run."),
        DocumentIn(document_id="b", title="Unrelated", text="A recipe for bread."),
    ]

    results = retrieve("How do I deploy FastAPI?", docs, limit=1)

    assert results[0].document_id == "a"
    assert results[0].score > 0
