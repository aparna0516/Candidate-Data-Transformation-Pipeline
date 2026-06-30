"""Date normalization."""

from __future__ import annotations

import dateparser


def normalize_date(value: str | None) -> str | None:
    """Normalize a free-form date to YYYY-MM."""

    if not value:
        return None
    parsed = dateparser.parse(value, settings={"PREFER_DAY_OF_MONTH": "first"})
    if parsed is None:
        return None
    return parsed.strftime("%Y-%m")
