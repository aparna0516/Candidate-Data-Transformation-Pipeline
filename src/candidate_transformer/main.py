"""Typer CLI for the candidate transformer."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from candidate_transformer.pipeline import run_pipeline
from candidate_transformer.utils import write_json_file

app = typer.Typer(help="Deterministic candidate data transformation pipeline.")


@app.command()
def transform(
    csv: Optional[Path] = typer.Option(None, "--csv", help="Path to recruiter CSV input."),
    resume: Optional[Path] = typer.Option(None, "--resume", help="Path to resume PDF input."),
    config: Optional[Path] = typer.Option(None, "--config", help="Path to projection config JSON."),
    output: Path = typer.Option(..., "--output", help="Path for final JSON output."),
    canonical_output: Optional[Path] = typer.Option(None, "--canonical-output", help="Optional canonical JSON output path."),
) -> None:
    """Transform candidate source data into final JSON."""

    def progress(message: str) -> None:
        typer.echo(f"[candidate-transformer] {message}")

    candidate, projected = run_pipeline(csv, resume, config, progress=progress)
    write_json_file(output, projected)
    progress(f"Wrote projected output to {output}")

    if canonical_output:
        write_json_file(canonical_output, candidate.model_dump(mode="json"))
        progress(f"Wrote canonical output to {canonical_output}")


if __name__ == "__main__":
    app()
