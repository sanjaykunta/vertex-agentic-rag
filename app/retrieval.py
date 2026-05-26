import math
import re
from collections import Counter
from dataclasses import dataclass

from app.models import DocumentIn


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


@dataclass(frozen=True)
class Chunk:
    document_id: str
    title: str
    text: str
    score: float = 0.0

    @property
    def citation(self) -> str:
        return f"{self.title} ({self.document_id})"


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def chunk_document(document: DocumentIn, max_words: int = 180) -> list[Chunk]:
    words = document.text.split()
    if not words:
        return []
    chunks = []
    for index in range(0, len(words), max_words):
        text = " ".join(words[index : index + max_words])
        chunks.append(Chunk(document_id=document.document_id, title=document.title, text=text))
    return chunks


def retrieve(question: str, documents: list[DocumentIn], limit: int) -> list[Chunk]:
    query_terms = Counter(tokenize(question))
    if not query_terms:
        return []

    scored: list[Chunk] = []
    for document in documents:
        for chunk in chunk_document(document):
            terms = Counter(tokenize(chunk.text))
            overlap = sum(min(query_terms[token], terms[token]) for token in query_terms)
            norm = math.sqrt(sum(v * v for v in terms.values())) or 1.0
            score = overlap / norm
            if score > 0:
                scored.append(Chunk(chunk.document_id, chunk.title, chunk.text, score))

    return sorted(scored, key=lambda item: item.score, reverse=True)[:limit]
