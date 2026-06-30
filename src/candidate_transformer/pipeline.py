"""End-to-end candidate transformation pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from candidate_transformer.merger import merge_sources
from candidate_transformer.models import Candidate, ParsedCandidateData
from candidate_transformer.parsers.csv_parser import parse_recruiter_csv
from candidate_transformer.parsers.resume_parser import parse_resume_pdf
from candidate_transformer.projection import project_candidate
from candidate_transformer.utils import read_json_file
from candidate_transformer.validator import validate_canonical

Progress = Callable[[str], None]


def run_pipeline(
    csv_path: Path | None,
    resume_path: Path | None,
    config_path: Path | None,
    progress: Progress | None = None,
) -> tuple[Candidate, dict[str, Any]]:
    """Run all pipeline stages and return canonical plus projected output."""

    log = progress or (lambda _message: None)
    sources: list[ParsedCandidateData] = []

    if csv_path:
        log("Parsing recruiter CSV")
        csv_data = parse_recruiter_csv(csv_path)
        if csv_data:
            sources.append(csv_data)
        else:
            log("Recruiter CSV was missing or malformed; continuing")

    if resume_path:
        log("Parsing resume PDF")
        resume_data = parse_resume_pdf(resume_path)
        if resume_data:
            sources.append(resume_data)
        else:
            log("Resume PDF was missing or malformed; continuing")

    log("Merging sources into canonical model")
    candidate = validate_canonical(merge_sources(sources))

    log("Applying projection configuration")
    config = read_json_file(config_path) if config_path else {}
    projected = project_candidate(candidate, config)
    return candidate, projected
