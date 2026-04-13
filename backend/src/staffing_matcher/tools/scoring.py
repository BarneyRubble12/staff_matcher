"""Combined scoring utilities for pre-filter ranking."""

from __future__ import annotations

from staffing_matcher.core.settings import ScoringWeights


def combined_deterministic_score(
    skill_score: float,
    seniority_score: float,
    cert_score: float,
    availability_score: float,
    weights: ScoringWeights,
) -> float:
    """
    Weighted sum of deterministic dimensions only.
    
    Used for pre-filter ranking BEFORE LLM scoring.
    Semantic score is 0 at this stage — redistribute its weight proportionally.
    
    Args:
        skill_score: Skill match score (0.0-1.0)
        seniority_score: Seniority alignment score (0.0-1.0)
        cert_score: Certification match score (0.0-1.0)
        availability_score: Availability timing score (0.0-1.0)
        weights: Scoring weights configuration
    
    Returns:
        Combined deterministic score (0.0-1.0)
    """
    # Calculate total weight excluding semantic (which isn't available yet)
    total_weight = (
        weights.skill_match + weights.seniority + weights.cert_match + weights.availability
    )
    
    # Normalize weights to sum to 1.0 (redistribute semantic weight proportionally)
    return (
        skill_score * weights.skill_match / total_weight
        + seniority_score * weights.seniority / total_weight
        + cert_score * weights.cert_match / total_weight
        + availability_score * weights.availability / total_weight
    )
