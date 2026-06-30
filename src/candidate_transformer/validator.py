"""Validation for canonical and projected records."""

from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator
from pydantic import ValidationError

from candidate_transformer.models import Candidate


PROJECTED_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": True,
    "properties": {
        "candidate_id": {"type": ["string", "null"]},
        "full_name": {"type": ["string", "null"]},
        "emails": {"type": "array", "items": {"type": "string"}},
        "phones": {"type": "array", "items": {"type": "string"}},
        "overall_confidence": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
        "provenance": {"type": "array"},
    },
}


def validate_canonical(candidate: Candidate) -> Candidate:
    """Validate canonical candidate data using Pydantic."""

    try:
        return Candidate.model_validate(candidate.model_dump())
    except ValidationError:
        data = candidate.model_dump()
        data["overall_confidence"] = None
        return Candidate.model_validate(data)


def validate_projected(payload: dict[str, Any], on_error: str = "null") -> dict[str, Any]:
    """Validate projected output. Invalid values become null unless configured to error."""

    validator = Draft202012Validator(PROJECTED_SCHEMA)
    errors = list(validator.iter_errors(payload))
    if not errors:
        return payload
    if on_error == "error":
        messages = "; ".join(error.message for error in errors)
        raise ValueError(f"Projected output failed validation: {messages}")

    fixed = dict(payload)
    for error in errors:
        if error.path:
            fixed[str(error.path[0])] = None
    return fixed
