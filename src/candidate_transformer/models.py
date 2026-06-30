"""Pydantic models for parsed inputs and the canonical candidate schema."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


SourceName = Literal["recruiter_csv", "resume_pdf"]


class ProvenanceEntry(BaseModel):
    """Records where a canonical field came from and how it was produced."""

    field: str
    source: SourceName
    method: str
    confidence: float = Field(ge=0.0, le=1.0)


class ExperienceEntry(BaseModel):
    """A normalized work experience item."""

    title: str | None = None
    company: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    description: str | None = None


class EducationEntry(BaseModel):
    """A normalized education item."""

    institution: str | None = None
    degree: str | None = None
    field: str | None = None
    graduation_date: str | None = None


class Candidate(BaseModel):
    """Canonical internal model. Do not change this schema."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str | None = None
    full_name: str | None = None
    emails: list[str] = Field(default_factory=list)
    phones: list[str] = Field(default_factory=list)
    location: str | None = None
    headline: str | None = None
    years_experience: float | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    provenance: list[ProvenanceEntry] = Field(default_factory=list)
    overall_confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class ParsedCandidateData(BaseModel):
    """Intermediate parsed source payload before canonical merge."""

    source: SourceName
    candidate_id: str | None = None
    full_name: str | None = None
    emails: list[str] = Field(default_factory=list)
    phones: list[str] = Field(default_factory=list)
    location: str | None = None
    headline: str | None = None
    years_experience: float | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    methods: dict[str, str] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)
