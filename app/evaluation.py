from datetime import datetime, timezone

from app.agent import RagAgent
from app.models import EvalCase, EvalResult, EvalSummary


def evaluate(agent: RagAgent, cases: list[EvalCase]) -> EvalSummary:
    results: list[EvalResult] = []
    for case in cases:
        response = agent.answer(case.question)
        answer_lower = response.answer.lower()
        matched = [term for term in case.expected_terms if term.lower() in answer_lower]
        score = len(matched) / len(case.expected_terms) if case.expected_terms else 1.0
        results.append(
            EvalResult(
                id=case.id,
                question=case.question,
                answer=response.answer,
                expected_terms=case.expected_terms,
                matched_terms=matched,
                score=round(score, 3),
            )
        )
    average = sum(result.score for result in results) / len(results) if results else 0.0
    return EvalSummary(evaluated_at=datetime.now(timezone.utc), cases=results, average_score=round(average, 3))
