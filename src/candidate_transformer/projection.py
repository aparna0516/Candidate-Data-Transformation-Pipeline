"""Configurable projection layer independent of the canonical model."""

from __future__ import annotations

from typing import Any

from candidate_transformer.models import Candidate
from candidate_transformer.validator import validate_projected

DEFAULT_PROJECTION_CONFIG: dict[str, Any] = {
    "fields": [
        "candidate_id",
        "full_name",
        "emails",
        "phones",
        "location",
        "headline",
        "years_experience",
        "skills",
        "experience",
        "education",
        "links",
    ],
    "include_confidence": True,
    "include_provenance": True,
    "on_missing": "null",
}


def project_candidate(candidate: Candidate, config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Project canonical candidate data into a configurable output shape."""

    cfg = {**DEFAULT_PROJECTION_CONFIG, **(config or {})}
    on_missing = cfg.get("on_missing", "null")
    canonical = candidate.model_dump(mode="json")
    output: dict[str, Any] = {}

    for field_spec in cfg.get("fields", DEFAULT_PROJECTION_CONFIG["fields"]):
        source_field, output_field = _resolve_field_spec(field_spec)
        if source_field not in canonical:
            _handle_missing(output, output_field, on_missing)
            continue
        value = canonical.get(source_field)
        if value is None:
            _handle_missing(output, output_field, on_missing)
        else:
            output[output_field] = value

    mappings = cfg.get("mappings", {})
    if isinstance(mappings, dict):
        for output_field, spec in mappings.items():
            source_field = spec.get("from") if isinstance(spec, dict) else spec
            if not isinstance(source_field, str) or source_field not in canonical:
                _handle_missing(output, output_field, on_missing)
                continue
            value = canonical.get(source_field)
            if value is None:
                _handle_missing(output, output_field, on_missing)
            else:
                output[output_field] = _apply_projection_normalization(value, spec)

    if cfg.get("include_confidence", True):
        output["overall_confidence"] = canonical.get("overall_confidence")
    if cfg.get("include_provenance", True):
        output["provenance"] = canonical.get("provenance", [])

    return validate_projected(output, on_error=on_missing)


def _resolve_field_spec(field_spec: Any) -> tuple[str, str]:
    if isinstance(field_spec, dict):
        source = str(field_spec.get("from") or field_spec.get("field") or "")
        target = str(field_spec.get("name") or field_spec.get("to") or source)
        return source, target
    field_name = str(field_spec)
    return field_name, field_name


def _handle_missing(output: dict[str, Any], field: str, on_missing: str) -> None:
    if on_missing == "error":
        raise ValueError(f"Missing required projection field: {field}")
    if on_missing == "omit":
        return
    output[field] = None


def _apply_projection_normalization(value: Any, spec: Any) -> Any:
    if not isinstance(spec, dict):
        return value
    normalizations = spec.get("normalization") or spec.get("normalizations") or []
    if isinstance(normalizations, str):
        normalizations = [normalizations]
    result = value
    for option in normalizations:
        if option == "first" and isinstance(result, list):
            result = result[0] if result else None
        elif option == "join" and isinstance(result, list):
            result = ", ".join(str(item) for item in result)
        elif option == "lower" and isinstance(result, str):
            result = result.lower()
    return result
