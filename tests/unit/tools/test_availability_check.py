"""Unit tests for availability checking tool."""

from datetime import date, timedelta

import pytest

from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
    SeniorityLevel,
)
from staffing_matcher.tools.availability_check import availability_check


@pytest.fixture
def opportunity() -> Opportunity:
    """Sample opportunity starting in 30 days."""
    return Opportunity(
        id="opp-001",
        title="Cloud Architect",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date.today() + timedelta(days=30),
        urgency="High",
    )


@pytest.fixture
def consultant() -> ConsultantProfile:
    """Sample consultant profile."""
    return ConsultantProfile(
        id="cons-001",
        name="Test Consultant",
        email="test@example.com",
        skills=[],
        certifications=[],
        seniority=SeniorityLevel.SENIOR,
        years_experience=8,
    )


@pytest.fixture
def config() -> dict:
    """Sample configuration."""
    return {"scoring": {"thresholds": {"availability_window_days": 14}}}


def test_available_status_perfect_score(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test Available status returns score of 1.0."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert "immediately available" in result["rationale"]


def test_notice_period_zero_score(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test Notice Period status returns score of 0.0."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.NOTICE_PERIOD,
        available_date=date.today() + timedelta(days=10),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "notice period" in result["rationale"].lower()


def test_available_soon_within_window(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test Available Soon with date well before start."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=opportunity.start_date - timedelta(days=20),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.8
    assert "Available" in result["rationale"]
    assert "before start" in result["rationale"]


def test_available_soon_tight_timing(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test Available Soon with date close to start."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=opportunity.start_date - timedelta(days=5),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.3
    assert "may be tight" in result["rationale"]


def test_available_soon_no_date(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test Available Soon without date specified."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "no date specified" in result["rationale"]


def test_on_assignment_ends_early(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test On Assignment with assignment ending well before start."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_ASSIGNMENT,
        available_date=opportunity.start_date - timedelta(days=25),
        current_assignment="Current Project",
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.6
    assert "assignment ends" in result["rationale"]


def test_on_assignment_ends_close_to_start(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test On Assignment with assignment ending close to start."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_ASSIGNMENT,
        available_date=opportunity.start_date - timedelta(days=7),
        current_assignment="Current Project",
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.2
    assert "limited transition time" in result["rationale"]


def test_on_assignment_no_end_date(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test On Assignment without end date."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_ASSIGNMENT,
        available_date=None,
        current_assignment="Current Project",
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "no end date" in result["rationale"]


def test_on_leave_returns_early(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test On Leave with return date well before start."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_LEAVE,
        available_date=opportunity.start_date - timedelta(days=20),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.5
    assert "Returns from leave" in result["rationale"]


def test_on_leave_returns_close_to_start(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test On Leave with return date close to start."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_LEAVE,
        available_date=opportunity.start_date - timedelta(days=5),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.1
    assert "ramp-up time" in result["rationale"]


def test_on_leave_no_return_date(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test On Leave without return date."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_LEAVE,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "no return date" in result["rationale"]


def test_details_include_dates(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test that details include all relevant dates."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=opportunity.start_date - timedelta(days=20),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert "availability_status" in result["details"]
    assert "available_date" in result["details"]
    assert "opportunity_start_date" in result["details"]
    assert result["details"]["available_date"] is not None
    assert result["details"]["opportunity_start_date"] == opportunity.start_date.isoformat()


def test_details_structure(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    config: dict,
) -> None:
    """Test that result details have correct structure."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    result = availability_check(opportunity, consultant, hr_record, config)

    assert "score" in result
    assert "rationale" in result
    assert "details" in result
    assert isinstance(result["score"], float)
    assert isinstance(result["rationale"], str)
    assert isinstance(result["details"], dict)
