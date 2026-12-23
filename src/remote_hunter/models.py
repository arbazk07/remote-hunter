from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class CandidateProfile(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    country: str = ""
    city: str = ""
    timezone: str = "Asia/Karachi"
    linkedin: str = ""
    headline: str = ""
    total_years: float = 0
    seniority: str = ""
    roles: list[str] = Field(default_factory=list)
    skills: dict[str, list[str]] = Field(default_factory=dict)
    target_roles: list[str] = Field(default_factory=list)
    excluded_roles: list[str] = Field(default_factory=list)
    countries_allowed: list[str] = Field(default_factory=lambda: ["WORLDWIDE_REMOTE"])
    remote_only: bool = True
    salary_min: float | None = None
    currencies: list[str] = Field(default_factory=lambda: ["USD", "EUR", "GBP"])
    employment_types: list[str] = Field(default_factory=lambda: ["full_time", "contract"])
    raw_evidence: list[str] = Field(default_factory=list)

class Job(BaseModel):
    source: str
    source_job_id: str
    company: str
    title: str
    url: HttpUrl
    company_url: HttpUrl | None = None
    application_url: HttpUrl | None = None
    location_text: str = ""
    remote: bool = False
    remote_evidence: list[str] = Field(default_factory=list)
    employment_type: str | None = None
    salary_text: str | None = None
    description: str = ""
    skills: list[str] = Field(default_factory=list)
    posted_at: datetime | None = None
    updated_at: datetime | None = None
    discovered_at: datetime
    verification_status: Literal["verified", "needs_review", "rejected"] = "needs_review"
    verification_notes: list[str] = Field(default_factory=list)

class MatchResult(BaseModel):
    job_key: str
    score: float
    priority: Literal["exceptional", "high", "medium", "low", "reject"]
    reasons: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    hard_reject_reason: str | None = None
