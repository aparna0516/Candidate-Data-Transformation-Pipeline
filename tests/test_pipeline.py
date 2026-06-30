from __future__ import annotations

import json
from pathlib import Path

import pytest

from candidate_transformer.merger import merge_sources
from candidate_transformer.models import Candidate, ParsedCandidateData
from candidate_transformer.pipeline import run_pipeline
from candidate_transformer.projection import project_candidate
from candidate_transformer.validator import validate_projected


def test_missing_resume_continues(tmp_path: Path) -> None:
    csv_path = tmp_path / "recruiter.csv"
    csv_path.write_text(
        "name,email,phone,current_company,title\n"
        "Ada Lovelace,ADA@example.com,+1 415 555 2671,Analytical Engines,ML Engineer\n",
        encoding="utf-8",
    )

    candidate, projected = run_pipeline(csv_path, tmp_path / "missing.pdf", None)

    assert candidate.full_name == "Ada Lovelace"
    assert projected["emails"] == ["ada@example.com"]


def test_invalid_phone_becomes_absent_not_crash() -> None:
    source = ParsedCandidateData(
        source="recruiter_csv",
        full_name="Grace Hopper",
        emails=["grace@example.com"],
        phones=["not-a-phone"],
        methods={"full_name": "direct", "emails": "direct", "phones": "direct"},
    )

    candidate = merge_sources([source])

    assert candidate.phones == []


def test_duplicate_emails_are_deduplicated_case_insensitively() -> None:
    recruiter = ParsedCandidateData(source="recruiter_csv", emails=["SAM@example.com"], methods={"emails": "direct"})
    resume = ParsedCandidateData(source="resume_pdf", emails=["sam@example.com"], methods={"emails": "regex"})

    candidate = merge_sources([resume, recruiter])

    assert candidate.emails == ["sam@example.com"]


def test_projection_config_renames_and_omits_missing() -> None:
    candidate = Candidate(full_name="Katherine Johnson", emails=["kj@example.com"], skills=["Python"])
    projected = project_candidate(
        candidate,
        {
            "fields": [{"from": "full_name", "name": "name"}, "missing_field"],
            "mappings": {"primary_email": {"from": "emails", "normalization": "first"}},
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "omit",
        },
    )

    assert projected == {"name": "Katherine Johnson", "primary_email": "kj@example.com"}


def test_schema_validation_sets_invalid_values_to_null() -> None:
    payload = {"emails": "not-a-list", "overall_confidence": 1.5}

    fixed = validate_projected(payload)

    assert fixed["emails"] is None
    assert fixed["overall_confidence"] is None


def test_projection_error_on_missing() -> None:
    with pytest.raises(ValueError):
        project_candidate(Candidate(), {"fields": ["full_name"], "on_missing": "error"})
