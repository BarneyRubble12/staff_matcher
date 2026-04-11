"""Skill matching tool for consultant-opportunity matching."""

from __future__ import annotations

from typing import Any

from langsmith import traceable

from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import ConsultantProfile, HrRecord, Opportunity

log = get_logger(__name__)


@traceable(name="skill-match-tool", tags=["tool", "deterministic"])
def skill_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict[str, Any],
) -> dict[str, Any]:
    """
    Calculate skill match score using requirement coverage (precision-based approach).

    ALGORITHM:
    Uses set intersection to calculate what percentage of required skills the consultant possesses.
    Formula: score = |required ∩ consultant| / |required|

    JUSTIFICATION:
    While the docstring mentions "Jaccard similarity", this implementation uses a precision-based
    approach (requirement coverage) rather than true Jaccard similarity for the following reasons:

    1. REQUIREMENT-FOCUSED: In staffing, we care primarily whether the consultant has what we need,
       not the total overlap relative to all skills. A consultant with 20 skills who matches 2/3
       requirements is just as good as one with 3 skills who matches 2/3.

    2. DOESN'T PENALIZE BREADTH: True Jaccard (intersection/union) would penalize consultants with
       diverse skill sets. Example:
       - Required: [Python, AWS, Docker]
       - Consultant A: [Python, AWS] → Precision: 2/3=0.67, Jaccard: 2/5=0.40
       - Consultant B: [Python, AWS, React, Node, K8s, etc.] → Precision: 2/3=0.67, Jaccard: 2/10=0.20
       Consultant B has more skills but gets penalized under Jaccard.

    3. INTUITIVE INTERPRETATION: "This person has 67% of required skills" is clearer than
       "33% skill overlap" for business users.

    4. ALIAS RESOLUTION: Skills are normalized before matching (e.g., "AWS" = "Amazon Web Services")
       via the alias resolver in the normalization layer.

    Args:
        opportunity: The opportunity being matched
        consultant: The consultant profile being evaluated
        hr_record: The HR record for the consultant (unused in this tool)
        config: Configuration dict containing thresholds

    Returns:
        dict with keys:
            - score: float between 0.0 and 1.0 (percentage of required skills matched)
            - rationale: str explaining the score with matched/missing skills
            - details: dict with required_skills, consultant_skills, matched_skills, missing_skills
    """
    try:
        # Convert to sets for efficient set operations (intersection, difference)
        # Skills have already been normalized by the alias resolver before reaching this tool
        required_skills = set(opportunity.required_skills)
        consultant_skills = set(consultant.skills)

        # Edge case: If no skills are required, give perfect score
        # This handles opportunities that are skill-agnostic (e.g., pure management roles)
        if not required_skills:
            return {
                "score": 1.0,
                "rationale": "No specific skills required",
                "details": {
                    "required_skills": list(required_skills),
                    "consultant_skills": list(consultant_skills),
                    "matched_skills": [],
                    "missing_skills": [],
                },
            }

        # Set intersection: skills that appear in both required and consultant sets
        matched_skills = required_skills & consultant_skills
        
        # Set difference: skills required but not possessed by consultant
        missing_skills = required_skills - consultant_skills

        # Calculate precision: what percentage of required skills does the consultant have?
        # This is NOT true Jaccard similarity (which would be intersection/union)
        if not required_skills:
            score = 1.0
        else:
            score = len(matched_skills) / len(required_skills)

        # Generate human-readable rationale based on score thresholds
        # Thresholds: 1.0 = perfect, >=0.7 = strong, >=0.4 = partial, <0.4 = weak
        if score == 1.0:
            rationale = f"Perfect match: all {len(required_skills)} required skills present"
        elif score >= 0.7:
            rationale = (
                f"Strong match: {len(matched_skills)}/{len(required_skills)} "
                f"required skills. Missing: {', '.join(sorted(missing_skills))}"
            )
        elif score >= 0.4:
            rationale = (
                f"Partial match: {len(matched_skills)}/{len(required_skills)} "
                f"required skills. Missing: {', '.join(sorted(missing_skills))}"
            )
        else:
            rationale = (
                f"Weak match: only {len(matched_skills)}/{len(required_skills)} "
                f"required skills. Missing: {', '.join(sorted(missing_skills))}"
            )

        # Return structured result with score, rationale, and detailed breakdown
        # Details are sorted for consistent output and easier debugging
        return {
            "score": score,
            "rationale": rationale,
            "details": {
                "required_skills": sorted(required_skills),
                "consultant_skills": sorted(consultant_skills),
                "matched_skills": sorted(matched_skills),
                "missing_skills": sorted(missing_skills),
            },
        }
    except Exception as e:
        log.error(
            "tool_error",
            tool="skill_match",
            candidate_id=consultant.id,
            opportunity_id=opportunity.id,
            error=str(e),
            exc_info=True,
        )
        raise
