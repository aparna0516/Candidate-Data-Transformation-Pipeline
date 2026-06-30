"""Skill normalization with deterministic fuzzy matching."""

from __future__ import annotations

from rapidfuzz import fuzz, process

DEFAULT_SKILL_MAP: dict[str, str] = {
    "python": "Python",
    "python3": "Python",
    "python programming": "Python",
    "machine learning": "Machine Learning",
    "machine learning engineer": "Machine Learning",
    "ml": "Machine Learning",
    "sql": "SQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "data engineering": "Data Engineering",
    "aws": "AWS",
    "docker": "Docker",
    "pandas": "Pandas",
}


def normalize_skill(value: str, mapping: dict[str, str] | None = None) -> str | None:
    """Normalize a skill using exact and conservative fuzzy matching."""

    if not value or not value.strip():
        return None
    skill_map = {k.casefold(): v for k, v in (mapping or DEFAULT_SKILL_MAP).items()}
    cleaned = " ".join(value.replace("/", " ").split()).strip()
    key = cleaned.casefold()
    if key in skill_map:
        return skill_map[key]

    match = process.extractOne(key, skill_map.keys(), scorer=fuzz.WRatio)
    if match and match[1] >= 92:
        return skill_map[match[0]]
    return cleaned.title() if cleaned.isupper() else cleaned


def normalize_skills(values: list[str], mapping: dict[str, str] | None = None) -> list[str]:
    """Normalize and deduplicate a skill list."""

    seen: set[str] = set()
    normalized: list[str] = []
    for value in values:
        item = normalize_skill(value, mapping)
        if not item:
            continue
        key = item.casefold()
        if key not in seen:
            seen.add(key)
            normalized.append(item)
    return normalized
