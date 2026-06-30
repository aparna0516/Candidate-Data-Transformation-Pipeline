# Multi-Source Candidate Data Transformer

A deterministic Python 3.12 project that merges exactly two candidate data sources into one canonical profile:

- Structured source: Recruiter CSV
- Unstructured source: Resume PDF

The implementation follows this pipeline:

```text
Input Sources
-> Parsing
-> Canonical Extraction
-> Normalization
-> Merge
-> Confidence Assignment
-> Provenance Generation
-> Validation
-> Projection Layer
-> Final JSON Output
```

No LLM APIs, OCR, LinkedIn, GitHub API, ATS JSON, or recruiter notes are used.

## Requirements

- Python 3.12
- Local installation of the dependencies in `requirements.txt`

Primary libraries used:

- `pydantic`
- `pdfplumber`
- `python-docx`
- `phonenumbers`
- `dateparser`
- `pycountry`
- `rapidfuzz`
- `jsonschema`
- `typer`
- `pytest`

`python-docx` is included as an approved project dependency for document workflows, though this assignment intentionally implements only recruiter CSV and resume PDF sources.

## Installation

```powershell
cd "C:\Users\Aparna Pendyal\Documents\multi-source-candidate-data-transformer"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `py -3.12` is not installed on your machine, install Python 3.12 first or use the available Python interpreter for local experimentation.

## Project Structure

```text
multi-source-candidate-data-transformer/
  main.py
  pyproject.toml
  requirements.txt
  README.md
  input/
    recruiter.csv
    resume.pdf
    default_config.json
    config.json
  output/
    sample_canonical_output.json
    sample_default_output.json
    sample_custom_projection_output.json
  src/
    main.py
    candidate_transformer/
      models.py
      pipeline.py
      parsers/
        csv_parser.py
        resume_parser.py
      normalizers/
        phone.py
        date.py
        skills.py
        country.py
      merger.py
      confidence.py
      projection.py
      validator.py
      utils.py
  tests/
    test_pipeline.py
```

## How to Run

Default schema projection:

```powershell
python main.py --csv input\recruiter.csv --resume input\resume.pdf --config input\default_config.json --output output\result.json
```

Custom projection:

```powershell
python main.py --csv input\recruiter.csv --resume input\resume.pdf --config input\config.json --output output\custom_result.json
```

Optional canonical output:

```powershell
python main.py --csv input\recruiter.csv --resume input\resume.pdf --config input\default_config.json --output output\result.json --canonical-output output\canonical.json
```

The CLI prints progress messages for parsing, merging, projection, and output writing.

## Web Frontend

The project also includes a lightweight FastAPI frontend that visualizes the backend pipeline for interviews and demos.

Install the full requirements, then run:

```powershell
uvicorn frontend.app:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

The web app provides:

- Drag-and-drop upload for recruiter CSV, resume PDF, and optional projection JSON
- Animated pipeline stages
- Merge table showing recruiter CSV vs resume PDF vs final canonical values
- Provenance table with extraction methods and confidence
- Confidence dashboard
- Validation and graceful degradation messages
- Candidate summary cards
- Raw canonical JSON with copy and download controls

The frontend imports and invokes the existing `run_pipeline(...)` function used by the CLI. It does not replace the backend transformation logic.

## Example Output

The default projection includes canonical fields, provenance, and confidence:

```json
{
  "candidate_id": "cand_2252e35d6fb1",
  "full_name": "Jane Doe",
  "emails": ["jane.doe@example.com"],
  "phones": ["+14155552671"],
  "headline": "Machine Learning Engineer",
  "skills": ["Python", "SQL", "Machine Learning", "Docker", "AWS"],
  "overall_confidence": 0.883
}
```

The custom projection in `input/config.json` renames fields and maps selected canonical fields:

```json
{
  "id": "cand_2252e35d6fb1",
  "name": "Jane Doe",
  "primary_email": "jane.doe@example.com",
  "primary_phone": "+14155552671",
  "skill_summary": "Python, SQL, Machine Learning, Docker, AWS"
}
```

Complete generated examples are in `output/`.

## Projection Configuration

Projection is independent of the canonical model. It supports:

- Field selection with `fields`
- Field renaming with objects like `{ "from": "full_name", "name": "name" }`
- Field mapping with `mappings`
- Simple projection normalization: `first`, `join`, `lower`
- `include_confidence`
- `include_provenance`
- `on_missing`: `null`, `omit`, or `error`

Missing or invalid projected values become `null` unless `on_missing` is set to `error`.

## Merge Policy

Scalar conflicts are resolved by fixed source priority:

1. Recruiter CSV
2. Resume PDF

List fields such as emails, phones, and skills are deduplicated while preserving source priority order.

Every populated field receives provenance:

- `field`
- `source`
- `method`
- `confidence`

## Normalization

- Phones are normalized to E.164 with `phonenumbers`.
- Emails are lowercased.
- Countries can be normalized to ISO-3166 alpha-2 with `pycountry`.
- Dates can be normalized to `YYYY-MM` with `dateparser`.
- Skills are normalized through a deterministic mapping plus conservative fuzzy matching.

Examples:

```text
python3 -> Python
Python Programming -> Python
Machine Learning Engineer -> Machine Learning
```

## Tests

```powershell
python -m pytest
```

Covered cases:

- Missing resume
- Invalid phone
- Duplicate emails
- Projection config
- Schema validation
- Projection `error` behavior

## Assumptions

- The CSV parser reads the first row as the candidate record.
- Resume parsing uses extractable PDF text only.
- Unknown values become `null` or empty lists rather than invented values.
- The canonical internal `Candidate` schema is fixed and projection never mutates it.
- The pipeline is deterministic: same inputs and config produce the same outputs.

## Limitations

- No OCR is performed.
- Resume section detection is intentionally simple and regex-based.
- Only one candidate is processed per run.
- Only recruiter CSV and resume PDF are supported.
- Confidence scores are deterministic heuristics, not statistical predictions.
