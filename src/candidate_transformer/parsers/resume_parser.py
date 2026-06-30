"""Resume PDF parser using pdfplumber and deterministic regex heuristics."""

from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

from candidate_transformer.models import EducationEntry, ExperienceEntry, ParsedCandidateData
from candidate_transformer.utils import clean_lines, stable_candidate_id

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
LINK_RE = re.compile(r"\bhttps?://[^\s)]+|\blinkedin\.com/[^\s)]+|\bgithub\.com/[^\s)]+", re.IGNORECASE)
YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\+?\s+years?", re.IGNORECASE)
SECTION_HEADERS = {"skills", "education", "experience", "work experience", "professional experience"}


def extract_text_from_pdf(path: Path) -> str:
    """Extract text from a PDF. Returns an empty string for malformed files."""

    if not path.exists():
        return ""
    try:
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:
        return ""


def parse_resume_pdf(path: Path) -> ParsedCandidateData | None:
    """Parse resume PDF content into intermediate candidate data."""

    text = extract_text_from_pdf(path)
    if not text.strip():
        return None

    lines = clean_lines(text)
    emails = EMAIL_RE.findall(text)
    phones = PHONE_RE.findall(text)
    links = LINK_RE.findall(text)
    name = _detect_name(lines, emails)
    skills = _detect_skills(lines)
    education = _detect_education(lines)
    experience = _detect_experience(lines)
    years_experience = _detect_years(text)

    return ParsedCandidateData(
        source="resume_pdf",
        candidate_id=stable_candidate_id(emails[0] if emails else None, phones[0] if phones else None, name),
        full_name=name,
        emails=emails,
        phones=phones,
        headline=_detect_headline(lines, name),
        years_experience=years_experience,
        skills=skills,
        experience=experience,
        education=education,
        links=links,
        methods={
            "candidate_id": "regex",
            "full_name": "regex",
            "emails": "regex",
            "phones": "regex",
            "headline": "regex",
            "years_experience": "regex",
            "skills": "regex",
            "experience": "regex",
            "education": "regex",
            "links": "regex",
        },
        raw={"text_length": len(text)},
    )


def _detect_name(lines: list[str], emails: list[str]) -> str | None:
    for line in lines[:5]:
        if EMAIL_RE.search(line) or PHONE_RE.search(line):
            continue
        if line.casefold() in SECTION_HEADERS:
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(part[:1].isalpha() for part in words):
            return line
    if emails:
        local = emails[0].split("@", 1)[0].replace(".", " ").replace("_", " ")
        return local.title()
    return None


def _detect_headline(lines: list[str], name: str | None) -> str | None:
    for line in lines[:8]:
        if line == name or EMAIL_RE.search(line) or PHONE_RE.search(line):
            continue
        if line.casefold() in SECTION_HEADERS:
            continue
        return line
    return None


def _section_lines(lines: list[str], header_names: set[str]) -> list[str]:
    captured: list[str] = []
    in_section = False
    for line in lines:
        lowered = line.casefold().rstrip(":")
        if lowered in header_names:
            in_section = True
            continue
        if in_section and lowered in SECTION_HEADERS:
            break
        if in_section:
            captured.append(line)
    return captured


def _detect_skills(lines: list[str]) -> list[str]:
    skill_lines = _section_lines(lines, {"skills"})
    joined = ", ".join(skill_lines[:4])
    values = re.split(r"[,;|]", joined)
    return [value.strip(" -") for value in values if value.strip(" -")]


def _detect_education(lines: list[str]) -> list[EducationEntry]:
    education_lines = _section_lines(lines, {"education"})
    entries: list[EducationEntry] = []
    for line in education_lines[:3]:
        degree_match = re.search(r"\b(B\.?S\.?|M\.?S\.?|MBA|PhD|Bachelor|Master)[^,;-]*", line, re.IGNORECASE)
        institution = re.split(r"\s[-|]\s|,", line)[-1].strip() if line else None
        entries.append(EducationEntry(degree=degree_match.group(0) if degree_match else None, institution=institution))
    return entries


def _detect_experience(lines: list[str]) -> list[ExperienceEntry]:
    exp_lines = _section_lines(lines, {"experience", "work experience", "professional experience"})
    entries: list[ExperienceEntry] = []
    for line in exp_lines[:5]:
        if " at " in line.casefold():
            title, company = re.split(r"\s+at\s+", line, maxsplit=1, flags=re.IGNORECASE)
            entries.append(ExperienceEntry(title=title.strip(" -"), company=company.strip(" -")))
        elif line:
            entries.append(ExperienceEntry(description=line))
    return entries


def _detect_years(text: str) -> float | None:
    match = YEARS_RE.search(text)
    return float(match.group(1)) if match else None
