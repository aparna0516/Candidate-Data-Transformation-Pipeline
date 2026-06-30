"""Confidence scoring for merged candidate data."""

from __future__ import annotations

from candidate_transformer.models import SourceName

BASE_CONFIDENCE: dict[SourceName, float] = {
    "recruiter_csv": 0.95,
    "resume_pdf": 0.85,
}


def field_confidence(source: SourceName, method: str, normalized: bool, missing: bool = False) -> float:
    """Compute a field-level confidence score."""

    score = BASE_CONFIDENCE[source]
    if normalized:
        score += 0.02
    if method == "regex":
        score -= 0.05
    if missing:
        score -= 0.20
    return max(0.0, min(1.0, round(score, 3)))


def overall_confidence(scores: list[float]) -> float | None:
    """Average populated field confidence scores."""

    if not scores:
        return None
    return round(sum(scores) / len(scores), 3)
