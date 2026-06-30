"""Recruiter CSV parser."""

from __future__ import annotations

import csv
from pathlib import Path

from candidate_transformer.models import ExperienceEntry, ParsedCandidateData
from candidate_transformer.utils import stable_candidate_id


def parse_recruiter_csv(path: Path) -> ParsedCandidateData | None:
    """Parse the first recruiter CSV row into intermediate candidate data."""

    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
    except OSError:
        return None
    if not rows:
        return None

    row = {str(k or "").strip().casefold(): (v or "").strip() for k, v in rows[0].items()}
    name = row.get("name") or None
    email = row.get("email") or None
    phone = row.get("phone") or None
    company = row.get("current_company") or row.get("company") or None
    title = row.get("title") or None

    experience = []
    if company or title:
        experience.append(ExperienceEntry(company=company, title=title))

    return ParsedCandidateData(
        source="recruiter_csv",
        candidate_id=stable_candidate_id(email, phone, name),
        full_name=name,
        emails=[email] if email else [],
        phones=[phone] if phone else [],
        headline=title,
        experience=experience,
        methods={
            "candidate_id": "direct",
            "full_name": "direct",
            "emails": "direct",
            "phones": "direct",
            "headline": "direct",
            "experience": "direct",
        },
        raw=row,
    )
