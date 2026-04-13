"""Core Pydantic models for domain entities."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class AvailabilityStatus(StrEnum):
    """Consultant availability status."""

    AVAILABLE = "Available"
    AVAILABLE_SOON = "Available Soon"
    ON_ASSIGNMENT = "On Assignment"
    ON_LEAVE = "On Leave"
    NOTICE_PERIOD = "Notice Period"


class SeniorityLevel(StrEnum):
    """Consultant seniority levels."""

    JUNIOR = "Junior"
    MID_LEVEL = "Mid-level"
    SENIOR = "Senior"
    PRINCIPAL = "Principal"
    PARTNER = "Partner"


class Opportunity(BaseModel):
    """Opportunity from CRM system."""

    id: str = Field(description="Unique opportunity identifier")
    title: str = Field(description="Opportunity title/role name")
    description: str = Field(description="Free-text opportunity description")
    required_skills: list[str] = Field(
        default_factory=list, description="Required technical skills"
    )
    required_certifications: list[str] = Field(
        default_factory=list, description="Required certifications"
    )
    required_seniority: SeniorityLevel = Field(description="Required seniority level")
    region: str = Field(description="Geographic region")
    start_date: date = Field(description="Expected start date")
    urgency: str = Field(description="Urgency level (High, Medium, Low)")
    headcount: int = Field(default=1, ge=1, description="Number of consultants needed")
    client_name: str | None = Field(default=None, description="Client name")
    industry: str | None = Field(default=None, description="Client industry")


class ConsultantProfile(BaseModel):
    """Consultant profile from Engage system."""

    id: str = Field(description="Unique consultant identifier")
    name: str = Field(description="Consultant full name")
    email: str = Field(description="Consultant email")
    skills: list[str] = Field(default_factory=list, description="Technical skills")
    certifications: list[str] = Field(
        default_factory=list, description="Professional certifications"
    )
    seniority: SeniorityLevel = Field(description="Current seniority level")
    bio: str = Field(default="", description="Professional bio/summary")
    project_history: list[str] = Field(
        default_factory=list, description="Past project descriptions"
    )
    industries: list[str] = Field(default_factory=list, description="Industry experience")
    years_experience: int = Field(ge=0, description="Total years of experience")


class HrRecord(BaseModel):
    """HR record from Workday system."""

    id: str = Field(description="Consultant ID (matches ConsultantProfile.id)")
    availability_status: AvailabilityStatus = Field(description="Current availability status")
    available_date: date | None = Field(
        default=None, description="Date when consultant becomes available"
    )
    current_assignment: str | None = Field(default=None, description="Current project assignment")
    region: str = Field(description="Home region/office location")
    billing_tier: str = Field(description="Billing tier/rate category")
    certifications: list[str] = Field(
        default_factory=list, description="Certifications from HR system"
    )


class DimensionScore(BaseModel):
    """Score for a single matching dimension."""

    score: float = Field(ge=0.0, le=1.0, description="Normalized score (0.0-1.0)")
    rationale: str = Field(description="Natural language explanation of the score")
    details: dict[str, str | float | list[str] | None] = Field(
        default_factory=dict, description="Additional metadata for this dimension"
    )


class MatchResult(BaseModel):
    """Result of matching a consultant to an opportunity."""

    consultant_id: str = Field(description="Consultant identifier")
    consultant_name: str = Field(description="Consultant name")
    opportunity_id: str = Field(description="Opportunity identifier")
    final_score: float = Field(ge=0.0, le=1.0, description="Weighted final match score (0.0-1.0)")
    dimension_scores: dict[str, DimensionScore] = Field(
        description="Scores for each matching dimension (skill_match, cert_match, etc.)"
    )
    overall_rationale: str = Field(description="Natural language summary of the match quality")
    gaps: list[str] = Field(
        default_factory=list, description="Missing skills, certifications, or other gaps"
    )
    availability_status: AvailabilityStatus = Field(description="Consultant availability status")
    available_date: date | None = Field(
        default=None, description="Date when consultant becomes available"
    )


class SingleMatchRequest(BaseModel):
    """Request to match consultants to a single opportunity (opportunity_id in path)."""

    max_results: int = Field(
        default=10, ge=1, le=100, description="Maximum number of results to return"
    )


class MatchRequest(BaseModel):
    """Request to match consultants to an opportunity."""

    opportunity_id: str = Field(description="Opportunity to match against")
    max_results: int = Field(
        default=10, ge=1, le=100, description="Maximum number of results to return"
    )


class MatchResponse(BaseModel):
    """Response containing ranked match results."""

    opportunity_id: str = Field(description="Opportunity that was matched")
    matches: list[MatchResult] = Field(description="Ranked list of consultant matches")
    total_candidates_evaluated: int = Field(description="Total number of consultants evaluated")


class JobStatus(StrEnum):
    """Status of a background job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class JobSubmittedResponse(BaseModel):
    """Response when a match job is submitted."""

    job_id: str = Field(description="Unique job identifier")
    status: JobStatus = Field(description="Current job status")
    poll_url: str = Field(description="URL to poll for job status")


class JobStatusResponse(BaseModel):
    """Response for job status polling."""

    job_id: str = Field(description="Unique job identifier")
    opportunity_id: str = Field(description="Opportunity being matched")
    status: JobStatus = Field(description="Current job status")
    created_at: datetime = Field(description="When the job was created")
    completed_at: datetime | None = Field(default=None, description="When the job completed")
    results: list[MatchResult] | None = Field(
        default=None, description="Match results (only when status=complete)"
    )
    error: str | None = Field(default=None, description="Error message (only when status=failed)")
