"""Integration tests for the complete matching pipeline."""

from __future__ import annotations

from datetime import date

import pytest

from staffing_matcher.agent.matcher import ConsultantMatcher
from staffing_matcher.connectors.json_file import JsonFileConnector
from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
    SeniorityLevel,
)
from staffing_matcher.core.settings import load_settings
from staffing_matcher.normaliser.alias_resolver import AliasResolver
from staffing_matcher.normaliser.consultant_normaliser import ConsultantNormaliser
from staffing_matcher.normaliser.hr_normaliser import HrNormaliser
from staffing_matcher.normaliser.opportunity_normaliser import OpportunityNormaliser


@pytest.fixture
def settings():
    """Load settings from config file."""
    return load_settings()


@pytest.fixture
def config(settings):
    """Create config dict from settings."""
    return {
        "scoring": {
            "weights": {
                "skill_match": settings.scoring.weights.skill_match,
                "seniority": settings.scoring.weights.seniority,
                "cert_match": settings.scoring.weights.cert_match,
                "availability": settings.scoring.weights.availability,
                "semantic": settings.scoring.weights.semantic,
            },
            "thresholds": {
                "min_skill_match": settings.scoring.thresholds.min_skill_match,
                "min_cert_match": settings.scoring.thresholds.min_cert_match,
                "availability_window_days": settings.scoring.thresholds.availability_window_days,
            },
        }
    }


@pytest.fixture
def alias_resolver(settings):
    """Create alias resolver."""
    return AliasResolver(settings.alias_map)


@pytest.fixture
def opportunity_normaliser(alias_resolver):
    """Create opportunity normaliser."""
    return OpportunityNormaliser(alias_resolver)


@pytest.fixture
def consultant_normaliser(alias_resolver):
    """Create consultant normaliser."""
    return ConsultantNormaliser(alias_resolver)


@pytest.fixture
def hr_normaliser(alias_resolver):
    """Create HR normaliser."""
    return HrNormaliser(alias_resolver)


def test_end_to_end_matching_with_sample_data(
    settings, config, opportunity_normaliser, consultant_normaliser, hr_normaliser
):
    """Test complete matching pipeline with sample data files."""
    # Load data from sample files
    crm_connector = JsonFileConnector(settings.data_sources.crm_file)
    engage_connector = JsonFileConnector(settings.data_sources.engage_file)
    workday_connector = JsonFileConnector(settings.data_sources.workday_file)

    raw_opportunities = crm_connector.load()
    raw_consultants = engage_connector.load()
    raw_hr_records = workday_connector.load()

    # Normalize data
    opportunities = opportunity_normaliser.normalise_batch(raw_opportunities)
    consultants = consultant_normaliser.normalise_batch(raw_consultants)
    hr_records = hr_normaliser.normalise_batch(raw_hr_records)

    # Create matcher
    matcher = ConsultantMatcher(config)

    # Match first opportunity
    opportunity = opportunities[0]
    matches = matcher.match(opportunity, consultants, hr_records, max_results=5)

    # Verify results
    assert len(matches) > 0
    assert len(matches) <= 5
    assert all(match.opportunity_id == opportunity.id for match in matches)
    assert all(0.0 <= match.final_score <= 1.0 for match in matches)

    # Verify matches are sorted by score (descending)
    scores = [match.final_score for match in matches]
    assert scores == sorted(scores, reverse=True)

    # Verify each match has all dimension scores
    for match in matches:
        assert "skill_match" in match.dimension_scores
        assert "cert_match" in match.dimension_scores
        assert "seniority" in match.dimension_scores
        assert "availability" in match.dimension_scores


def test_matching_filters_unavailable_consultants(config):
    """Test that consultants on notice period are filtered out."""
    opportunity = Opportunity(
        id="test-opp",
        title="Test",
        description="Test opportunity",
        required_skills=["Python"],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 6, 1),
        urgency="High",
    )

    consultants = [
        ConsultantProfile(
            id="cons-1",
            name="Available Consultant",
            email="available@test.com",
            skills=["Python"],
            certifications=[],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        ),
        ConsultantProfile(
            id="cons-2",
            name="Notice Period Consultant",
            email="notice@test.com",
            skills=["Python"],
            certifications=[],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        ),
    ]

    hr_records = [
        HrRecord(
            id="cons-1",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
        HrRecord(
            id="cons-2",
            availability_status=AvailabilityStatus.NOTICE_PERIOD,
            available_date=date(2026, 5, 15),
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
    ]

    matcher = ConsultantMatcher(config)
    matches = matcher.match(opportunity, consultants, hr_records)

    # Only the available consultant should be in results
    assert len(matches) == 1
    assert matches[0].consultant_id == "cons-1"


def test_matching_respects_skill_requirements(config):
    """Test that skill matching affects final scores."""
    opportunity = Opportunity(
        id="test-opp",
        title="Test",
        description="Test opportunity",
        required_skills=["Python", "AWS", "Docker"],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 6, 1),
        urgency="High",
    )

    consultants = [
        ConsultantProfile(
            id="cons-perfect",
            name="Perfect Match",
            email="perfect@test.com",
            skills=["Python", "AWS", "Docker"],
            certifications=[],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        ),
        ConsultantProfile(
            id="cons-partial",
            name="Partial Match",
            email="partial@test.com",
            skills=["Python"],
            certifications=[],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        ),
    ]

    hr_records = [
        HrRecord(
            id="cons-perfect",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
        HrRecord(
            id="cons-partial",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
    ]

    matcher = ConsultantMatcher(config)
    matches = matcher.match(opportunity, consultants, hr_records)

    # Perfect match should score higher than partial match
    assert len(matches) == 2
    assert matches[0].consultant_id == "cons-perfect"
    assert matches[1].consultant_id == "cons-partial"
    assert matches[0].final_score > matches[1].final_score


def test_matching_includes_gaps_in_results(config):
    """Test that missing skills and certifications are reported as gaps."""
    opportunity = Opportunity(
        id="test-opp",
        title="Test",
        description="Test opportunity",
        required_skills=["Python", "AWS", "Docker"],
        required_certifications=["AWS Certified Solutions Architect"],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 6, 1),
        urgency="High",
    )

    consultants = [
        ConsultantProfile(
            id="cons-1",
            name="Partial Match",
            email="partial@test.com",
            skills=["Python"],
            certifications=[],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        ),
    ]

    hr_records = [
        HrRecord(
            id="cons-1",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        ),
    ]

    matcher = ConsultantMatcher(config)
    matches = matcher.match(opportunity, consultants, hr_records)

    assert len(matches) == 1
    match = matches[0]

    # Check that gaps are reported
    assert len(match.gaps) > 0
    gap_text = " ".join(match.gaps)
    assert "AWS" in gap_text or "Docker" in gap_text
    assert "AWS Certified Solutions Architect" in gap_text


def test_max_results_limit(config):
    """Test that max_results parameter limits returned matches."""
    opportunity = Opportunity(
        id="test-opp",
        title="Test",
        description="Test opportunity",
        required_skills=["Python"],
        required_certifications=[],
        required_seniority=SeniorityLevel.SENIOR,
        region="Northeast",
        start_date=date(2026, 6, 1),
        urgency="High",
    )

    # Create 10 consultants
    consultants = [
        ConsultantProfile(
            id=f"cons-{i}",
            name=f"Consultant {i}",
            email=f"cons{i}@test.com",
            skills=["Python"],
            certifications=[],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        )
        for i in range(10)
    ]

    hr_records = [
        HrRecord(
            id=f"cons-{i}",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            region="Northeast",
            billing_tier="Senior",
            certifications=[],
        )
        for i in range(10)
    ]

    matcher = ConsultantMatcher(config)
    matches = matcher.match(opportunity, consultants, hr_records, max_results=3)

    # Should only return 3 matches
    assert len(matches) == 3
