"""Shared deterministic helper functions."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


def stable_candidate_id(*values: str | None) -> str:
    """Create a deterministic candidate id from stable source values."""

    joined = "|".join((value or "").strip().lower() for value in values if value)
    digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:12]
    return f"cand_{digest}" if digest else "cand_unknown"


def dedupe_preserve_order(values: Iterable[str | None]) -> list[str]:
    """Deduplicate strings case-insensitively while preserving first occurrence."""

    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value is None:
            continue
        cleaned = value.strip()
        if not cleaned:
            continue
        key = cleaned.casefold()
        if key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


def read_json_file(path: Path) -> dict[str, Any]:
    """Read a JSON object from disk, returning an empty dict if missing."""

    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def write_json_file(path: Path, payload: Any) -> None:
    """Write deterministic, pretty JSON output."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def clean_lines(text: str) -> list[str]:
    """Split text into non-empty, whitespace-normalized lines."""

    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]
