"""Unit tests for opportunity normaliser."""

from datetime import date

import pytest

from staffing_matcher.core.models import Opportunity, SeniorityLevel
from staffing_matcher.normaliser.alias_resolver import AliasResolver
from staffing_matcher.normaliser.opportunity_normaliser import OpportunityNormaliser


@pytest.fixture
def alias_resolver() -> AliasResolver:
    """Create alias resolver for testing."""
    return AliasResolver(
        {
            "Amazon Web Services": ["AWS", "aws"],
            "Python": ["python"],
        }
    )


@pytest.fixture
def normaliser(alias_resolver: AliasResolver) -> OpportunityNormaliser:
    """Create opportunity normaliser."""
    return OpportunityNormaliser(alias_resolver)


@pytest.fixture
def raw_opportunity() -> dict:
    """Sample raw opportunity data."""
    return {
        "id": "opp-001",
        "title": "Senior Cloud Architect",
        "description": "Cloud migration project",
        "required_skills": ["Python", "AWS", "Docker"],
        "required_certifications": ["AWS Certified Solutions Architect"],
        "required_seniority": "Senior",
        "region": "Northeast",
        "start_date": "2026-05-01",
        "urgency": "High",
        "headcount": 1,
        "client_name": "Test Client",
        "industry": "Financial Services",
    }


def test_normalise_complete_opportunity(
    normaliser: OpportunityNormaliser, raw_opportunity: dict
) -> None:
    """Test normalising complete opportunity data."""
    result = normaliser.normalise(raw_opportunity)

    assert isinstance(result, Opportunity)
    assert result.id == "opp-001"
    assert result.title == "Senior Cloud Architect"
    assert result.description == "Cloud migration project"
    assert result.required_seniority == SeniorityLevel.SENIOR
    assert result.region == "Northeast"
    assert result.start_date == date(2026, 5, 1)
    assert result.urgency == "High"
    assert result.headcount == 1
    assert result.client_name == "Test Client"
    assert result.industry == "Financial Services"


def test_normalise_resolves_skill_aliases(
    normaliser: OpportunityNormaliser, raw_opportunity: dict
) -> None:
    """Test that skill aliases are resolved to canonical forms."""
    raw_opportunity["required_skills"] = ["python", "aws", "Docker"]
    result = normaliser.normalise(raw_opportunity)

    assert "Python" in result.required_skills
    assert "Amazon Web Services" in result.required_skills
    assert "Docker" in result.required_skills


def test_normalise_removes_duplicate_skills(
    normaliser: OpportunityNormaliser, raw_opportunity: dict
) -> None:
    """Test that duplicate skills are removed after alias resolution."""
    raw_opportunity["required_skills"] = ["Python", "python", "AWS", "aws"]
    result = normaliser.normalise(raw_opportunity)

    assert result.required_skills == ["Python", "Amazon Web Services"]


def test_normalise_optional_fields_default(
    normaliser: OpportunityNormaliser, raw_opportunity: dict
) -> None:
    """Test that optional fields default correctly."""
    del raw_opportunity["headcount"]
    del raw_opportunity["client_name"]
    del raw_opportunity["industry"]

    result = normaliser.normalise(raw_opportunity)

    assert result.headcount == 1
    assert result.client_name is None
    assert result.industry is None


def test_normalise_empty_skills_list(
    normaliser: OpportunityNormaliser, raw_opportunity: dict
) -> None:
    """Test normalising with empty skills list."""
    raw_opportunity["required_skills"] = []
    result = normaliser.normalise(raw_opportunity)

    assert result.required_skills == []


def test_normalise_batch(normaliser: OpportunityNormaliser, raw_opportunity: dict) -> None:
    """Test normalising batch of opportunities."""
    raw_data_list = [raw_opportunity, {**raw_opportunity, "id": "opp-002"}]
    results = normaliser.normalise_batch(raw_data_list)

    assert len(results) == 2
    assert all(isinstance(opp, Opportunity) for opp in results)
    assert results[0].id == "opp-001"
    assert results[1].id == "opp-002"


def test_normalise_date_object(normaliser: OpportunityNormaliser, raw_opportunity: dict) -> None:
    """Test normalising when start_date is already a date object."""
    raw_opportunity["start_date"] = date(2026, 5, 1)
    result = normaliser.normalise(raw_opportunity)

    assert result.start_date == date(2026, 5, 1)
