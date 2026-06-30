"""Country normalization."""

from __future__ import annotations

import pycountry


def normalize_country(value: str | None) -> str | None:
    """Return ISO-3166 alpha-2 for a country-like value."""

    if not value:
        return None
    cleaned = value.strip()
    if len(cleaned) == 2:
        country = pycountry.countries.get(alpha_2=cleaned.upper())
        return country.alpha_2 if country else None
    try:
        return pycountry.countries.lookup(cleaned).alpha_2
    except LookupError:
        return None
