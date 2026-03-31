"""BDD-style integration tests for observability features."""

from __future__ import annotations

import re
from datetime import date
from io import StringIO
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from staffing_matcher.agent.matcher import ConsultantMatcher
from staffing_matcher.api.main import app
from staffing_matcher.core.logging import configure_logging
from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
    SeniorityLevel,
)
from staffing_matcher.core.settings import Settings, load_settings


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
        },
        "langchain_tracing_v2": False,
        "env": "local",
    }


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_opportunity():
    """Create a sample opportunity."""
    return Opportunity(
        id="opp-001",
        title="Senior Python Developer",
        description="Senior developer role",
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        required_certifications=["AWS Certified Developer"],
        required_seniority=SeniorityLevel.SENIOR,
        region="North America",
        start_date=date(2024, 4, 1),
        urgency="High",
        client_name="Acme Corp",
    )


@pytest.fixture
def sample_consultants():
    """Create sample consultants with varying skill overlap."""
    return [
        ConsultantProfile(
            id="consultant-001",
            name="Alice Smith",
            email="alice@example.com",
            skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
            certifications=["AWS Certified Developer"],
            seniority=SeniorityLevel.SENIOR,
            years_experience=8,
        ),
        ConsultantProfile(
            id="consultant-002",
            name="Bob Jones",
            email="bob@example.com",
            skills=["Java", "Spring"],  # Very low overlap
            certifications=[],
            seniority=SeniorityLevel.JUNIOR,
            years_experience=2,
        ),
    ]


@pytest.fixture
def sample_hr_records():
    """Create sample HR records."""
    return [
        HrRecord(
            id="consultant-001",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            current_assignment=None,
            certifications=[],
            region="North America",
            billing_tier="Senior",
        ),
        HrRecord(
            id="consultant-002",
            availability_status=AvailabilityStatus.AVAILABLE,
            available_date=None,
            current_assignment=None,
            certifications=[],
            region="North America",
            billing_tier="Junior",
        ),
    ]


class TestObservabilityScenarios:
    """BDD-style tests for observability features."""

    def test_match_run_emits_structured_log_per_candidate(
        self, config, sample_opportunity, sample_consultants, sample_hr_records
    ):
        """
        Scenario: Match run emits structured log per candidate
        Given a valid opportunity and a pool of candidates
        When I call POST /match/{opportunity_id}
        Then a "candidate_scored" log event is emitted for each candidate
        And each log event contains opportunity_id, candidate_id, and final_score
        """
        # Given: a valid opportunity and a pool of candidates
        matcher = ConsultantMatcher(config)

        # When: the scoring pipeline runs
        with patch("staffing_matcher.agent.graph.logger") as mock_logger:
            results = matcher.match(
                opportunity=sample_opportunity,
                consultants=sample_consultants,
                hr_records=sample_hr_records,
                max_results=10,
            )

            # Then: a "candidate_scored" log event is emitted for each candidate
            # Count calls to info and warning (low scores use warning)
            info_calls = [
                call for call in mock_logger.info.call_args_list
                if len(call[0]) > 0 and call[0][0] == "candidate_scored"
            ]
            warning_calls = [
                call for call in mock_logger.warning.call_args_list
                if len(call[0]) > 0 and call[0][0] == "candidate_scored"
            ]
            
            total_scored_logs = len(info_calls) + len(warning_calls)
            assert total_scored_logs == len(sample_consultants)

            # And: each log event contains opportunity_id, candidate_id, and final_score
            all_calls = info_calls + warning_calls
            for call in all_calls:
                kwargs = call[1]
                assert "opportunity_id" in kwargs
                assert "candidate_id" in kwargs
                assert "final_score" in kwargs
                assert kwargs["opportunity_id"] == sample_opportunity.id

    def test_request_logging_captures_duration(self, client):
        """
        Scenario: Request logging captures duration
        Given the API is running
        When I make any request to a matching endpoint
        Then the response contains an X-Request-ID header
        And a request log event is emitted with method, path, status_code, and duration_ms
        """
        # Given: the API is running
        # When: I make any request to a matching endpoint
        with patch("staffing_matcher.api.middleware.log") as mock_log:
            response = client.get("/health")

            # Then: the response contains an X-Request-ID header
            assert "X-Request-ID" in response.headers
            assert response.headers["X-Request-ID"] is not None

            # And: a request log event is emitted with method, path, status_code, and duration_ms
            assert mock_log.info.called
            call_args = mock_log.info.call_args
            assert call_args[0][0] == "request_completed"
            assert "method" in call_args[1]
            assert "path" in call_args[1]
            assert "status_code" in call_args[1]
            assert "duration_ms" in call_args[1]
            assert isinstance(call_args[1]["duration_ms"], (int, float))
            assert call_args[1]["duration_ms"] >= 0

    def test_low_quality_match_logged_at_warning(
        self, config, sample_opportunity, sample_consultants, sample_hr_records
    ):
        """
        Scenario: Low-quality match logged at WARNING
        Given a candidate with very low skill overlap with an opportunity
        When the scoring pipeline runs
        Then the "candidate_scored" event for that candidate is emitted at WARNING level
        """
        # Given: a candidate with very low skill overlap (consultant-002 has Java/Spring, not Python)
        matcher = ConsultantMatcher(config)

        # When: the scoring pipeline runs
        with patch("staffing_matcher.agent.graph.logger") as mock_logger:
            results = matcher.match(
                opportunity=sample_opportunity,
                consultants=sample_consultants,
                hr_records=sample_hr_records,
                max_results=10,
            )

            # Then: the "candidate_scored" event for that candidate is emitted at WARNING level
            warning_calls = [
                call for call in mock_logger.warning.call_args_list
                if len(call[0]) > 0 and call[0][0] == "candidate_scored"
            ]

            # At least one warning should be logged (for the low-quality match)
            assert len(warning_calls) > 0

            # Verify that the low-quality candidate (consultant-002) was logged at WARNING
            low_quality_logs = [
                call for call in warning_calls
                if call[1].get("candidate_id") == "consultant-002"
            ]
            assert len(low_quality_logs) > 0

            # Verify the score is indeed low (< 0.3)
            for call in low_quality_logs:
                assert call[1]["final_score"] < 0.3
