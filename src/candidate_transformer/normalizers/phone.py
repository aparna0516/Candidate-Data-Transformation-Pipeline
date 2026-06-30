"""Phone number normalization."""

from __future__ import annotations

import phonenumbers


def normalize_phone(value: str, default_region: str = "US") -> str | None:
    """Normalize a phone number to E.164, returning None if invalid."""

    try:
        parsed = phonenumbers.parse(value, default_region)
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(parsed):
        return None
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
