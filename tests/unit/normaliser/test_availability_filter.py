"""Unit tests for availability filter."""

from datetime import date, timedelta

import pytest

from staffing_matcher.core.models import AvailabilityStatus, HrRecord, Opportunity, SeniorityLevel
from staffing_matcher.normaliser.availability_filter import AvailabilityFilter


@pytest.fixture
def availability_filter() -> AvailabilityFilter:
    """Create availability filter with default settings."""
    return AvailabilityFilter(availability_window_days=14)


@pytest.fixture
def opportunity() -> Opportunity:
    """Sample opportunity starting in 30 days."""
    return Opportunity(
        id="opp-001",
        title="Test Opportunity",
        description="Test",
        required_skills=[],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date.today() + timedelta(days=30),
        urgency="High",
    )


def test_available_status_included(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test that Available status is always included."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is True


def test_notice_period_excluded(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test that Notice Period status is always excluded."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.NOTICE_PERIOD,
        available_date=date.today() + timedelta(days=10),
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is False


def test_available_soon_within_window(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test Available Soon with date within window is included."""
    available_date = opportunity.start_date - timedelta(days=20)
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=available_date,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is True


def test_available_soon_outside_window(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test Available Soon with date outside window is excluded."""
    available_date = opportunity.start_date - timedelta(days=5)
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=available_date,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is False


def test_on_assignment_with_early_available_date(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test On Assignment with early available_date is included."""
    available_date = opportunity.start_date - timedelta(days=30)
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_ASSIGNMENT,
        available_date=available_date,
        current_assignment="Current Project",
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is True


def test_on_leave_with_return_date(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test On Leave with return date before window is included."""
    available_date = opportunity.start_date - timedelta(days=20)
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.ON_LEAVE,
        available_date=available_date,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is True


def test_conditional_status_without_date_excluded(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test conditional status without available_date is excluded."""
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=None,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert availability_filter.is_available(hr_record, opportunity) is False


def test_filter_available_returns_available_ids(
    availability_filter: AvailabilityFilter, opportunity: Opportunity
) -> None:
    """Test filter_available returns only available consultant IDs."""
    hr_records = [
        HrRecord(
            id="cons-001",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
        HrRecord(
            id="cons-002",
            availability_status=AvailabilityStatus.NOTICE_PERIOD,
            available_date=date.today(),
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
        HrRecord(
            id="cons-003",
            availability_status=AvailabilityStatus.AVAILABLE_SOON,
            available_date=opportunity.start_date - timedelta(days=20),
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
    ]

    result = availability_filter.filter_available(hr_records, opportunity)

    assert result == ["cons-001", "cons-003"]


def test_custom_availability_window(opportunity: Opportunity) -> None:
    """Test custom availability window configuration."""
    filter_30_days = AvailabilityFilter(availability_window_days=30)

    available_date = opportunity.start_date - timedelta(days=35)
    hr_record = HrRecord(
        id="cons-001",
        availability_status=AvailabilityStatus.AVAILABLE_SOON,
        available_date=available_date,
        region="Northeast",
        billing_tier="Senior",
        certifications=[],
    )

    assert filter_30_days.is_available(hr_record, opportunity) is True
