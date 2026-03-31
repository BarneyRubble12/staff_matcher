"""Unit tests for skill matching tool."""

from datetime import date

import pytest

from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
    SeniorityLevel,
)
from staffing_matcher.tools.skill_match import skill_match


@pytest.fixture
def opportunity() -> Opportunity:
    """Sample opportunity with required skills."""
    return Opportunity(
        id="opp-001",
        title="Cloud Architect",
        description="Test",
        required_skills=["Python", "AWS", "Docker"],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )


@pytest.fixture
def consultant() -> ConsultantProfile:
    """Sample consultant profile."""
    return ConsultantProfile(
        id="cons-001",
        name="Test Consultant",
        email="test@example.com",
        skills=["Python", "AWS", "Docker", "Kubernetes"],
        certifications=[],
        seniority=SeniorityLevel.SENIOR,
        years_experience=8,
    )


@pytest.fixture
def hr_record() -> HrRecord:
    """Sample HR record."""
    return HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )


@pytest.fixture
def config() -> dict:
    """Sample configuration."""
    return {"scoring": {"thresholds": {"min_skill_match": 0.3}}}


def test_perfect_skill_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test perfect skill match returns score of 1.0."""
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert "Perfect match" in result["rationale"]
    assert result["details"]["matched_skills"] == ["AWS", "Docker", "Python"]
    assert result["details"]["missing_skills"] == []


def test_partial_skill_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test partial skill match calculates correct score."""
    consultant.skills = ["Python", "AWS"]
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == pytest.approx(2 / 3)
    assert "Partial match" in result["rationale"] or "Strong match" in result["rationale"]
    assert set(result["details"]["matched_skills"]) == {"Python", "AWS"}
    assert result["details"]["missing_skills"] == ["Docker"]


def test_no_skill_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test no skill match returns score of 0.0."""
    consultant.skills = ["Java", "Spring", "Hibernate"]
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "Weak match" in result["rationale"]
    assert result["details"]["matched_skills"] == []
    assert set(result["details"]["missing_skills"]) == {"Python", "AWS", "Docker"}


def test_no_required_skills(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test opportunity with no required skills returns 1.0."""
    opportunity.required_skills = []
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert "No specific skills required" in result["rationale"]


def test_consultant_has_extra_skills(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that extra consultant skills don't reduce score."""
    consultant.skills = ["Python", "AWS", "Docker", "Kubernetes", "Terraform", "Java"]
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert len(result["details"]["consultant_skills"]) == 6
    assert len(result["details"]["matched_skills"]) == 3


def test_single_skill_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test matching only one of three required skills."""
    consultant.skills = ["Python"]
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == pytest.approx(1 / 3)
    assert result["details"]["matched_skills"] == ["Python"]
    assert set(result["details"]["missing_skills"]) == {"AWS", "Docker"}


def test_case_sensitive_matching(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that skill matching is case-sensitive (relies on normaliser for aliases)."""
    consultant.skills = ["python", "aws", "docker"]
    result = skill_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0


def test_details_structure(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that result details have correct structure."""
    result = skill_match(opportunity, consultant, hr_record, config)

    assert "score" in result
    assert "rationale" in result
    assert "details" in result
    assert "required_skills" in result["details"]
    assert "consultant_skills" in result["details"]
    assert "matched_skills" in result["details"]
    assert "missing_skills" in result["details"]
    assert isinstance(result["score"], float)
    assert isinstance(result["rationale"], str)
    assert isinstance(result["details"], dict)
