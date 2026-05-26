import logging
from typing import Protocol

from app.config import Settings
from app.retrieval import Chunk

logger = logging.getLogger(__name__)


class LlmClient(Protocol):
    def answer(self, question: str, context: list[Chunk]) -> str:
        ...


class VertexGeminiClient:
    def __init__(self, settings: Settings):
        from google import genai

        self.settings = settings
        self.client = genai.Client(
            vertexai=True,
            project=settings.google_cloud_project,
            location=settings.google_cloud_location,
        )

    def answer(self, question: str, context: list[Chunk]) -> str:
        context_block = "\n\n".join(
            f"Source: {chunk.citation}\n{chunk.text}" for chunk in context
        )
        prompt = f"""You are a concise enterprise AI assistant.
Answer only from the provided sources. If the sources do not contain the answer, say what is missing.

Sources:
{context_block}

Question: {question}
"""
        response = self.client.models.generate_content(
            model=self.settings.vertex_model,
            contents=prompt,
        )
        return response.text or ""


class LocalHeuristicClient:
    """Deterministic local fallback for tests and no-credential runs."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def answer(self, question: str, context: list[Chunk]) -> str:
        if not context:
            return "I do not have enough source material to answer that yet."
        top = context[0]
        return (
            f"Based on {top.citation}, the most relevant information is: "
            f"{top.text[:700]}"
        )


def build_llm_client(settings: Settings) -> LlmClient:
    if settings.vertex_enabled:
        try:
            return VertexGeminiClient(settings)
        except Exception as exc:
            logger.warning("Falling back to local LLM client", extra={"extra": {"error": str(exc)}})
    return LocalHeuristicClient(settings)
