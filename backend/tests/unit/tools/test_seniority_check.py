"""Unit tests for seniority checking tool."""

from datetime import date

import pytest

from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
    SeniorityLevel,
)
from staffing_matcher.tools.seniority_check import seniority_check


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
    return {}


def test_exact_seniority_match(hr_record: HrRecord, config: dict) -> None:
    """Test exact seniority match returns 1.0."""
    opportunity = Opportunity(
        id="opp-001",
        title="Senior Engineer",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.SENIOR,
        years_experience=8,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert "Exact seniority match" in result["rationale"]
    assert result["details"]["level_difference"] == 0


def test_one_level_above_overqualified(hr_record: HrRecord, config: dict) -> None:
    """Test consultant one level above required (overqualified)."""
    opportunity = Opportunity(
        id="opp-001",
        title="Senior Engineer",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.PRINCIPAL,
        years_experience=12,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.8
    assert "one level above" in result["rationale"]
    assert "Overqualified" in result["rationale"]
    assert result["details"]["level_difference"] == 1


def test_one_level_below_underqualified(hr_record: HrRecord, config: dict) -> None:
    """Test consultant one level below required (underqualified)."""
    opportunity = Opportunity(
        id="opp-001",
        title="Senior Engineer",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.MID_LEVEL,
        years_experience=5,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.5
    assert "one level below" in result["rationale"]
    assert "Underqualified" in result["rationale"]
    assert result["details"]["level_difference"] == -1


def test_two_levels_above(hr_record: HrRecord, config: dict) -> None:
    """Test consultant two levels above required."""
    opportunity = Opportunity(
        id="opp-001",
        title="Mid-level Engineer",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.MID_LEVEL,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.PRINCIPAL,
        years_experience=12,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.3
    assert "2 levels above" in result["rationale"]
    assert "Significantly overqualified" in result["rationale"]
    assert result["details"]["level_difference"] == 2


def test_two_levels_below(hr_record: HrRecord, config: dict) -> None:
    """Test consultant two levels below required."""
    opportunity = Opportunity(
        id="opp-001",
        title="Principal Engineer",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.PRINCIPAL,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.MID_LEVEL,
        years_experience=5,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "2 levels below" in result["rationale"]
    assert "Significantly underqualified" in result["rationale"]
    assert result["details"]["level_difference"] == -2


def test_junior_to_partner_gap(hr_record: HrRecord, config: dict) -> None:
    """Test maximum gap (Junior to Partner)."""
    opportunity = Opportunity(
        id="opp-001",
        title="Partner",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.PARTNER,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.JUNIOR,
        years_experience=2,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "4 levels below" in result["rationale"]


def test_all_seniority_levels_have_rank() -> None:
    """Test that all seniority levels are in the hierarchy."""
    from staffing_matcher.tools.seniority_check import SENIORITY_HIERARCHY

    assert SeniorityLevel.JUNIOR in SENIORITY_HIERARCHY
    assert SeniorityLevel.MID_LEVEL in SENIORITY_HIERARCHY
    assert SeniorityLevel.SENIOR in SENIORITY_HIERARCHY
    assert SeniorityLevel.PRINCIPAL in SENIORITY_HIERARCHY
    assert SeniorityLevel.PARTNER in SENIORITY_HIERARCHY


def test_details_structure(hr_record: HrRecord, config: dict) -> None:
    """Test that result details have correct structure."""
    opportunity = Opportunity(
        id="opp-001",
        title="Senior Engineer",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 5, 1),
        urgency="High",
    )
    consultant = ConsultantProfile(
        id="cons-001",
        name="Test",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.SENIOR,
        years_experience=8,
    )

    result = seniority_check(opportunity, consultant, hr_record, config)

    assert "score" in result
    assert "rationale" in result
    assert "details" in result
    assert "required_seniority" in result["details"]
    assert "consultant_seniority" in result["details"]
    assert "level_difference" in result["details"]
