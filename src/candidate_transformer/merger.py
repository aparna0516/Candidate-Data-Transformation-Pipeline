"""Canonical merge stage with deterministic source priority."""

from __future__ import annotations

from candidate_transformer.confidence import field_confidence, overall_confidence
from candidate_transformer.models import Candidate, ParsedCandidateData, ProvenanceEntry
from candidate_transformer.normalizers.phone import normalize_phone
from candidate_transformer.normalizers.skills import normalize_skills
from candidate_transformer.utils import dedupe_preserve_order, stable_candidate_id

SOURCE_PRIORITY = {"recruiter_csv": 0, "resume_pdf": 1}
SCALAR_FIELDS = ["candidate_id", "full_name", "location", "headline", "years_experience"]
LIST_FIELDS = ["emails", "phones", "skills", "experience", "education", "links"]


def merge_sources(sources: list[ParsedCandidateData], default_phone_region: str = "US") -> Candidate:
    """Merge parsed source data into the canonical Candidate model."""

    ordered = sorted(sources, key=lambda item: SOURCE_PRIORITY[item.source])
    candidate = Candidate()
    provenance: list[ProvenanceEntry] = []
    scores: list[float] = []

    for field in SCALAR_FIELDS:
        for source in ordered:
            value = getattr(source, field)
            if value is None or value == "":
                continue
            setattr(candidate, field, value)
            score = field_confidence(source.source, source.methods.get(field, "direct"), normalized=False)
            provenance.append(ProvenanceEntry(field=field, source=source.source, method=source.methods.get(field, "direct"), confidence=score))
            scores.append(score)
            break

    email_values: list[str] = []
    phone_values: list[str] = []
    skill_values: list[str] = []
    for source in ordered:
        email_values.extend(email.lower().strip() for email in source.emails if email)
        for phone in source.phones:
            normalized = normalize_phone(phone, default_phone_region)
            if normalized:
                phone_values.append(normalized)
                _add_provenance(provenance, scores, "phones", source, "normalized", True)
        if source.emails:
            _add_provenance(provenance, scores, "emails", source, source.methods.get("emails", "direct"), True)
        if source.skills:
            skill_values.extend(source.skills)
            _add_provenance(provenance, scores, "skills", source, "normalized", True)

    candidate.emails = dedupe_preserve_order(email_values)
    candidate.phones = dedupe_preserve_order(phone_values)
    candidate.skills = normalize_skills(skill_values)
    candidate.experience = _dedupe_model_list([item for source in ordered for item in source.experience])
    candidate.education = _dedupe_model_list([item for source in ordered for item in source.education])
    candidate.links = dedupe_preserve_order([link for source in ordered for link in source.links])

    for field in ["experience", "education", "links"]:
        for source in ordered:
            if getattr(source, field):
                _add_provenance(provenance, scores, field, source, source.methods.get(field, "direct"), False)
                break

    if candidate.candidate_id is None:
        candidate.candidate_id = stable_candidate_id(candidate.emails[0] if candidate.emails else None, candidate.full_name)
    candidate.provenance = provenance
    candidate.overall_confidence = overall_confidence(scores)
    return candidate


def _add_provenance(
    provenance: list[ProvenanceEntry],
    scores: list[float],
    field: str,
    source: ParsedCandidateData,
    method: str,
    normalized: bool,
) -> None:
    score = field_confidence(source.source, source.methods.get(field, method), normalized=normalized)
    provenance.append(ProvenanceEntry(field=field, source=source.source, method=method, confidence=score))
    scores.append(score)


def _dedupe_model_list(values: list) -> list:
    seen: set[str] = set()
    result: list = []
    for value in values:
        key = value.model_dump_json(exclude_none=True)
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result
