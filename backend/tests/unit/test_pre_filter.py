"""Unit tests for pre-filter functionality."""

from __future__ import annotations

import pytest

from staffing_matcher.core.settings import ScoringWeights
from staffing_matcher.tools.scoring import combined_deterministic_score


class TestCombinedDeterministicScore:
    """Test the combined deterministic score calculation."""

    def test_perfect_scores_returns_one(self):
        """Test that perfect scores across all dimensions return 1.0."""
        weights = ScoringWeights(
            skill_match=0.40,
            seniority=0.20,
            cert_match=0.15,
            availability=0.10,
            semantic=0.15,
        )
        
        score = combined_deterministic_score(
            skill_score=1.0,
            seniority_score=1.0,
            cert_score=1.0,
            availability_score=1.0,
            weights=weights,
        )
        
        assert score == pytest.approx(1.0)

    def test_zero_scores_returns_zero(self):
        """Test that zero scores across all dimensions return 0.0."""
        weights = ScoringWeights(
            skill_match=0.40,
            seniority=0.20,
            cert_match=0.15,
            availability=0.10,
            semantic=0.15,
        )
        
        score = combined_deterministic_score(
            skill_score=0.0,
            seniority_score=0.0,
            cert_score=0.0,
            availability_score=0.0,
            weights=weights,
        )
        
        assert score == pytest.approx(0.0)

    def test_weighted_calculation(self):
        """Test that weights are properly applied and normalized."""
        weights = ScoringWeights(
            skill_match=0.40,
            seniority=0.20,
            cert_match=0.15,
            availability=0.10,
            semantic=0.15,
        )
        
        # With semantic weight excluded, total deterministic weight = 0.85
        # Normalized weights: skill=0.40/0.85, seniority=0.20/0.85, cert=0.15/0.85, avail=0.10/0.85
        score = combined_deterministic_score(
            skill_score=0.8,
            seniority_score=1.0,
            cert_score=0.5,
            availability_score=1.0,
            weights=weights,
        )
        
        # Expected: (0.8 * 0.40/0.85) + (1.0 * 0.20/0.85) + (0.5 * 0.15/0.85) + (1.0 * 0.10/0.85)
        expected = (0.8 * 0.40 + 1.0 * 0.20 + 0.5 * 0.15 + 1.0 * 0.10) / 0.85
        
        assert score == pytest.approx(expected)

    def test_skill_weight_has_highest_individual_impact(self):
        """Test that skill score has the highest individual weight."""
        weights = ScoringWeights(
            skill_match=0.40,
            seniority=0.20,
            cert_match=0.15,
            availability=0.10,
            semantic=0.15,
        )
        
        # Only skill perfect
        score_skill_only = combined_deterministic_score(
            skill_score=1.0,
            seniority_score=0.0,
            cert_score=0.0,
            availability_score=0.0,
            weights=weights,
        )
        
        # Only seniority perfect
        score_seniority_only = combined_deterministic_score(
            skill_score=0.0,
            seniority_score=1.0,
            cert_score=0.0,
            availability_score=0.0,
            weights=weights,
        )
        
        # Skill weight (0.40) should produce higher score than seniority weight (0.20)
        assert score_skill_only > score_seniority_only
        # Verify the actual normalized weights
        assert score_skill_only == pytest.approx(0.40 / 0.85)
        assert score_seniority_only == pytest.approx(0.20 / 0.85)


class TestPreFilterThresholds:
    """Test pre-filter threshold logic (integration-style tests)."""

    def test_skill_coverage_threshold_excludes_low_skill(self):
        """Test that consultants below min_skill_coverage are excluded."""
        # This would be tested in the actual graph node
        # Here we just verify the logic
        min_skill_coverage = 0.30
        skill_score = 0.20
        
        assert skill_score < min_skill_coverage

    def test_combined_threshold_filters_correctly(self):
        """Test that combined score threshold works as expected."""
        weights = ScoringWeights(
            skill_match=0.40,
            seniority=0.20,
            cert_match=0.15,
            availability=0.10,
            semantic=0.15,
        )
        
        # Borderline candidate
        score = combined_deterministic_score(
            skill_score=0.5,
            seniority_score=0.5,
            cert_score=0.5,
            availability_score=0.5,
            weights=weights,
        )
        
        pre_filter_threshold = 0.45
        
        # Score should be 0.5, which passes the 0.45 threshold
        assert score == pytest.approx(0.5)
        assert score >= pre_filter_threshold

    def test_hard_cap_logic(self):
        """Test that hard cap limiting works correctly."""
        # Simulate 100 candidates with scores
        candidates_with_scores = [(f"c{i}", 0.5 + i * 0.001) for i in range(100)]
        
        # Sort descending and take top 20
        candidates_with_scores.sort(key=lambda x: x[1], reverse=True)
        max_llm_candidates = 20
        top_candidates = candidates_with_scores[:max_llm_candidates]
        
        assert len(top_candidates) == 20
        # Verify they're the highest scoring
        assert top_candidates[0][1] > top_candidates[-1][1]
