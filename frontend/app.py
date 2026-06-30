"""FastAPI visualization layer for the candidate transformation pipeline."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Annotated

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from candidate_transformer.models import Candidate, ParsedCandidateData
from candidate_transformer.parsers.csv_parser import parse_recruiter_csv
from candidate_transformer.parsers.resume_parser import parse_resume_pdf
from candidate_transformer.pipeline import run_pipeline
from candidate_transformer.utils import read_json_file

app = FastAPI(title="Candidate Data Transformation Pipeline")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

PIPELINE_STAGES = [
    "Input Sources",
    "Parsing",
    "Canonical Extraction",
    "Normalization",
    "Merge",
    "Confidence Assignment",
    "Provenance Generation",
    "Validation",
    "Projection Layer",
    "Canonical Candidate Profile",
]

FIELD_LABELS = {
    "candidate_id": "Candidate ID",
    "full_name": "Name",
    "emails": "Email",
    "phones": "Phone",
    "headline": "Headline",
    "location": "Location",
    "years_experience": "Years Experience",
    "skills": "Skills",
    "experience": "Experience",
    "education": "Education",
    "links": "Links",
}


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    """Render the dashboard shell."""

    return templates.TemplateResponse(request, "index.html", {"stages": PIPELINE_STAGES})


@app.post("/api/transform")
async def transform_candidate(
    recruiter_csv: Annotated[UploadFile | None, File()] = None,
    resume_pdf: Annotated[UploadFile | None, File()] = None,
    projection_config: Annotated[UploadFile | None, File()] = None,
) -> JSONResponse:
    """Run the existing backend pipeline and return visualization data."""

    progress: list[str] = []
    warnings: list[str] = []
    with tempfile.TemporaryDirectory(prefix="candidate-ui-") as temp_name:
        temp_dir = Path(temp_name)
        csv_path = await _save_upload(recruiter_csv, temp_dir, "recruiter.csv")
        resume_path = await _save_upload(resume_pdf, temp_dir, "resume.pdf")
        config_path = await _save_upload(projection_config, temp_dir, "config.json")

        if csv_path is None:
            warnings.append("Recruiter CSV not provided. Continuing with available sources.")
        if resume_path is None:
            warnings.append("Resume not provided. Continuing using Recruiter CSV only.")

        source_snapshots = _parse_source_snapshots(csv_path, resume_path, warnings)
        config = read_json_file(config_path) if config_path else {}

        try:
            candidate, projected = run_pipeline(csv_path, resume_path, config_path, progress=progress.append)
            projection_error = None
        except Exception as exc:
            progress.append("Projection or validation failed; generating canonical profile with default projection")
            warnings.append(f"Projection could not be applied cleanly: {exc}")
            try:
                candidate, projected = run_pipeline(csv_path, resume_path, None, progress=progress.append)
                projection_error = str(exc)
            except Exception as fallback_exc:
                return JSONResponse(
                    status_code=200,
                    content={
                        "ok": False,
                        "message": f"Candidate profile could not be generated: {fallback_exc}",
                        "warnings": warnings,
                        "progress": progress,
                        "stages": _stage_payload(warnings, failed=True),
                    },
                )

    payload = _build_response(candidate, projected, source_snapshots, config, progress, warnings, projection_error)
    return JSONResponse(content=payload)


async def _save_upload(upload: UploadFile | None, temp_dir: Path, filename: str) -> Path | None:
    if upload is None or not upload.filename:
        return None
    destination = temp_dir / filename
    with destination.open("wb") as handle:
        shutil.copyfileobj(upload.file, handle)
    return destination


def _parse_source_snapshots(
    csv_path: Path | None,
    resume_path: Path | None,
    warnings: list[str],
) -> dict[str, ParsedCandidateData | None]:
    snapshots: dict[str, ParsedCandidateData | None] = {"recruiter_csv": None, "resume_pdf": None}
    if csv_path:
        snapshots["recruiter_csv"] = parse_recruiter_csv(csv_path)
        if snapshots["recruiter_csv"] is None:
            warnings.append("Recruiter CSV contained invalid rows. Valid rows were processed where possible.")
    if resume_path:
        snapshots["resume_pdf"] = parse_resume_pdf(resume_path)
        if snapshots["resume_pdf"] is None:
            warnings.append("Resume could not be parsed. Candidate profile generated from remaining valid sources.")
    return snapshots


def _build_response(
    candidate: Candidate,
    projected: dict[str, Any],
    snapshots: dict[str, ParsedCandidateData | None],
    config: dict[str, Any],
    progress: list[str],
    warnings: list[str],
    projection_error: str | None,
) -> dict[str, Any]:
    canonical = candidate.model_dump(mode="json")
    if projection_error:
        warnings.append("Custom projection failed, so the UI is showing the default projection.")

    return {
        "ok": True,
        "progress": progress,
        "warnings": warnings,
        "stages": _stage_payload(warnings),
        "candidate": canonical,
        "projected": projected,
        "mergeRows": _merge_rows(candidate, snapshots),
        "provenanceRows": _provenance_rows(candidate),
        "confidence": _confidence_summary(candidate),
        "validation": _validation_summary(candidate, projected, snapshots, warnings),
        "projection": _projection_summary(config, projected),
        "rawJson": json.dumps(canonical, indent=2, sort_keys=True),
        "projectedJson": json.dumps(projected, indent=2, sort_keys=True),
    }


def _stage_payload(warnings: list[str], failed: bool = False) -> list[dict[str, str]]:
    stages: list[dict[str, str]] = []
    for stage in PIPELINE_STAGES:
        status = "failed" if failed and stage == "Canonical Candidate Profile" else "completed"
        note = ""
        if warnings and stage in {"Parsing", "Validation"}:
            status = "warning"
            note = "Recoverable issues handled"
        stages.append({"name": stage, "status": status, "note": note})
    return stages


def _merge_rows(candidate: Candidate, snapshots: dict[str, ParsedCandidateData | None]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    recruiter = snapshots.get("recruiter_csv")
    resume = snapshots.get("resume_pdf")
    for field in ["full_name", "emails", "phones", "headline", "skills", "years_experience", "experience", "education", "links"]:
        final_value = getattr(candidate, field)
        rows.append(
            {
                "field": FIELD_LABELS[field],
                "fieldKey": field,
                "recruiter": _display_value(getattr(recruiter, field, None) if recruiter else None),
                "resume": _display_value(getattr(resume, field, None) if resume else None),
                "final": _display_value(final_value),
                "badge": _selection_badge(candidate, field),
            }
        )
    return rows


def _selection_badge(candidate: Candidate, field: str) -> str:
    sources = [entry.source for entry in candidate.provenance if entry.field == field]
    methods = [entry.method for entry in candidate.provenance if entry.field == field]
    if field in {"emails", "phones", "skills", "links"} and len(set(sources)) > 1:
        return "Merged"
    if "normalized" in methods or field in {"phones", "skills"}:
        return "Normalized"
    if sources[:1] == ["recruiter_csv"]:
        return "Selected from Recruiter CSV"
    if sources[:1] == ["resume_pdf"]:
        return "Selected from Resume PDF"
    return "No value"


def _provenance_rows(candidate: Candidate) -> list[dict[str, Any]]:
    return [
        {
            "field": FIELD_LABELS.get(entry.field, entry.field),
            "source": _source_label(entry.source),
            "method": entry.method,
            "confidence": entry.confidence,
            "confidencePercent": round(entry.confidence * 100),
        }
        for entry in candidate.provenance
    ]


def _confidence_summary(candidate: Candidate) -> dict[str, Any]:
    grouped: dict[str, list[float]] = {}
    for entry in candidate.provenance:
        grouped.setdefault(entry.field, []).append(entry.confidence)
    fields = [
        {
            "field": FIELD_LABELS.get(field, field),
            "score": round(sum(scores) / len(scores), 3),
            "percent": round((sum(scores) / len(scores)) * 100),
        }
        for field, scores in grouped.items()
    ]
    return {
        "overall": candidate.overall_confidence,
        "overallPercent": round((candidate.overall_confidence or 0) * 100),
        "fields": fields,
    }


def _validation_summary(
    candidate: Candidate,
    projected: dict[str, Any],
    snapshots: dict[str, ParsedCandidateData | None],
    warnings: list[str],
) -> list[dict[str, str]]:
    items = [
        {"level": "success", "message": "Canonical model validated"},
        {"level": "success", "message": "Projection schema validated"},
    ]
    for field in ["location", "years_experience"]:
        if getattr(candidate, field) is None:
            items.append({"level": "warning", "message": f"Missing {FIELD_LABELS[field].lower()} set to null"})

    source_phone_count = sum(len(source.phones) for source in snapshots.values() if source)
    if source_phone_count and not candidate.phones:
        items.append({"level": "warning", "message": "Invalid phone discarded"})
    if any(value is None for value in projected.values()):
        items.append({"level": "warning", "message": "Unknown or missing projected values represented as null"})
    for warning in warnings:
        items.append({"level": "warning", "message": warning})
    return items


def _projection_summary(config: dict[str, Any], projected: dict[str, Any]) -> dict[str, Any]:
    fields = config.get("fields", [])
    renamed: list[str] = []
    included: list[str] = []
    for spec in fields:
        if isinstance(spec, dict):
            source = str(spec.get("from") or spec.get("field") or "")
            target = str(spec.get("name") or spec.get("to") or source)
            included.append(source)
            if source != target:
                renamed.append(f"{source} -> {target}")
        else:
            included.append(str(spec))

    mappings = config.get("mappings", {})
    if isinstance(mappings, dict):
        renamed.extend(f"{value.get('from')} -> {key}" for key, value in mappings.items() if isinstance(value, dict))

    return {
        "applied": bool(config),
        "includedFields": included or list(projected.keys()),
        "renamedFields": renamed,
        "omittedFields": [],
        "missingPolicy": config.get("on_missing", "null") if config else "null",
        "includeConfidence": config.get("include_confidence", True) if config else True,
        "includeProvenance": config.get("include_provenance", True) if config else True,
    }


def _display_value(value: Any) -> str:
    if value is None or value == [] or value == "":
        return "null"
    if isinstance(value, list):
        if not value:
            return "null"
        if all(hasattr(item, "model_dump") for item in value):
            return "; ".join(_compact_dict(item.model_dump(exclude_none=True)) for item in value)
        return ", ".join(str(item) for item in value)
    if hasattr(value, "model_dump"):
        return _compact_dict(value.model_dump(exclude_none=True))
    return str(value)


def _compact_dict(value: dict[str, Any]) -> str:
    parts = [f"{key}: {item}" for key, item in value.items() if item not in (None, "", [])]
    return ", ".join(parts) if parts else "null"


def _source_label(source: str) -> str:
    return {"recruiter_csv": "Recruiter CSV", "resume_pdf": "Resume PDF"}.get(source, source)
