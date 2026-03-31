"""Unit tests for certification matching tool."""

from datetime import date

import pytest

from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
    SeniorityLevel,
)
from staffing_matcher.tools.cert_match import cert_match


@pytest.fixture
def opportunity() -> Opportunity:
    """Sample opportunity with required certifications."""
    return Opportunity(
        id="opp-001",
        title="Cloud Architect",
        description="Test",
        required_skills=[],
        required_certifications=["AWS Certified Solutions Architect", "CKA"],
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
        skills=[],
        certifications=["AWS Certified Solutions Architect"],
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
        certifications=["CKA"],
    )


@pytest.fixture
def config() -> dict:
    """Sample configuration."""
    return {"scoring": {"thresholds": {"min_cert_match": 0.0}}}


def test_perfect_cert_match_from_both_sources(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test perfect match when certs come from both Engage and Workday."""
    result = cert_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert "All 2 required certifications present" in result["rationale"]
    assert set(result["details"]["matched_certifications"]) == {
        "AWS Certified Solutions Architect",
        "CKA",
    }
    assert result["details"]["missing_certifications"] == []


def test_cert_union_from_engage_and_workday(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that certifications are merged as union from both sources."""
    consultant.certifications = ["AWS Certified Solutions Architect", "PMP"]
    hr_record.certifications = ["CKA", "PMP"]

    result = cert_match(opportunity, consultant, hr_record, config)

    assert set(result["details"]["consultant_certifications"]) == {
        "AWS Certified Solutions Architect",
        "CKA",
        "PMP",
    }


def test_partial_cert_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test partial certification match."""
    hr_record.certifications = []
    result = cert_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.5
    assert "Partial certification match" in result["rationale"]
    assert result["details"]["matched_certifications"] == ["AWS Certified Solutions Architect"]
    assert result["details"]["missing_certifications"] == ["CKA"]


def test_no_cert_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test no certification match."""
    consultant.certifications = ["PMP"]
    hr_record.certifications = ["CISSP"]

    result = cert_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert "No required certifications" in result["rationale"]
    assert result["details"]["matched_certifications"] == []
    assert set(result["details"]["missing_certifications"]) == {
        "AWS Certified Solutions Architect",
        "CKA",
    }


def test_no_required_certifications(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test opportunity with no required certifications."""
    opportunity.required_certifications = []
    result = cert_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert "No certifications required" in result["rationale"]


def test_consultant_has_extra_certifications(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that extra certifications don't reduce score."""
    consultant.certifications = ["AWS Certified Solutions Architect", "PMP", "CISSP"]
    hr_record.certifications = ["CKA", "GCP Professional Architect"]

    result = cert_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 1.0
    assert len(result["details"]["consultant_certifications"]) == 5


def test_duplicate_certifications_merged(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that duplicate certifications across sources are merged."""
    consultant.certifications = ["AWS Certified Solutions Architect", "CKA"]
    hr_record.certifications = ["CKA", "AWS Certified Solutions Architect"]

    result = cert_match(opportunity, consultant, hr_record, config)

    assert len(result["details"]["consultant_certifications"]) == 2
    assert result["score"] == 1.0


def test_empty_consultant_certifications(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test consultant with no certifications."""
    consultant.certifications = []
    hr_record.certifications = []

    result = cert_match(opportunity, consultant, hr_record, config)

    assert result["score"] == 0.0
    assert result["details"]["consultant_certifications"] == []


def test_details_structure(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict,
) -> None:
    """Test that result details have correct structure."""
    result = cert_match(opportunity, consultant, hr_record, config)

    assert "score" in result
    assert "rationale" in result
    assert "details" in result
    assert "required_certifications" in result["details"]
    assert "consultant_certifications" in result["details"]
    assert "matched_certifications" in result["details"]
    assert "missing_certifications" in result["details"]
