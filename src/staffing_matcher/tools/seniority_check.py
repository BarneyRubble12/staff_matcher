"""Seniority checking tool for consultant-opportunity matching."""

from __future__ import annotations

from typing import Any

from langsmith import traceable

from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import ConsultantProfile, HrRecord, Opportunity, SeniorityLevel

log = get_logger(__name__)

# SENIORITY HIERARCHY: Maps seniority levels to numeric ranks for comparison
# This enables mathematical operations (difference, comparison) on categorical data
# Hierarchy: Junior < Mid-Level < Senior < Principal < Partner
SENIORITY_HIERARCHY = {
    SeniorityLevel.JUNIOR: 0,      # Entry-level consultants
    SeniorityLevel.MID_LEVEL: 1,   # 2-5 years experience
    SeniorityLevel.SENIOR: 2,      # 5-10 years experience, technical leadership
    SeniorityLevel.PRINCIPAL: 3,   # 10+ years, strategic leadership
    SeniorityLevel.PARTNER: 4,     # Executive level, client relationships
}


@traceable(name="seniority-check-tool", tags=["tool", "deterministic"])
def seniority_check(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict[str, Any],
) -> dict[str, Any]:
    """
    Calculate seniority alignment score using hierarchical comparison.

    ALGORITHM:
    Compares consultant seniority rank against required seniority rank using the hierarchy.
    Score is based on the difference (delta) between ranks.

    SCORING LOGIC & BUSINESS JUSTIFICATION:
    - Exact match (delta=0): 1.0
      → Perfect fit, consultant is at the expected level
    
    - One level up (delta=+1, overqualified): 0.8
      → Acceptable but may be flight risk or too expensive
      → Example: Senior consultant for Mid-Level role
      → Reduced score accounts for retention risk
    
    - One level down (delta=-1, underqualified): 0.5
      → Risky but possible with mentorship
      → Example: Mid-Level consultant for Senior role
      → Lower score reflects capability gap
    
    - Two+ levels up (delta>=+2, significantly overqualified): 0.3
      → High flight risk, likely to leave quickly
      → Example: Principal for Junior role
      → Very low score but not zero (emergency staffing)
    
    - Two+ levels down (delta<=-2, significantly underqualified): 0.0
      → Unacceptable capability gap
      → Example: Junior for Principal role
      → Zero score = automatic exclusion

    Args:
        opportunity: The opportunity being matched
        consultant: The consultant profile being evaluated
        hr_record: The HR record for the consultant (unused in this tool)
        config: Configuration dict containing thresholds

    Returns:
        dict with keys:
            - score: float between 0.0 and 1.0
            - rationale: str explaining the score and level difference
            - details: dict with required/consultant seniority and numeric difference
    """
    try:
        # Extract seniority levels from opportunity and consultant
        required_level = opportunity.required_seniority
        consultant_level = consultant.seniority

        # Convert categorical seniority levels to numeric ranks for comparison
        required_rank = SENIORITY_HIERARCHY[required_level]
        consultant_rank = SENIORITY_HIERARCHY[consultant_level]

        # Calculate difference: positive = overqualified, negative = underqualified
        # Example: Senior (rank=2) for Mid-Level (rank=1) → difference = +1
        difference = consultant_rank - required_rank

        # Score based on seniority difference with business-driven thresholds
        if difference == 0:
            # Perfect match: consultant is exactly at the required level
            score = 1.0
            rationale = f"Exact seniority match: {consultant_level.value}"
        elif difference == 1:
            # One level overqualified: acceptable but not ideal
            # Risk: may leave for more challenging work or higher compensation
            score = 0.8
            rationale = (
                f"Consultant is one level above required ({consultant_level.value} vs "
                f"{required_level.value}). Overqualified but acceptable."
            )
        elif difference == -1:
            # One level underqualified: risky but possible with support
            # Risk: may struggle with responsibilities, needs mentorship
            score = 0.5
            rationale = (
                f"Consultant is one level below required ({consultant_level.value} vs "
                f"{required_level.value}). Underqualified but may be considered."
            )
        elif difference > 1:
            # Significantly overqualified: high flight risk
            # Example: Partner for Mid-Level role - will likely leave quickly
            score = 0.3
            rationale = (
                f"Consultant is {difference} levels above required ({consultant_level.value} vs "
                f"{required_level.value}). Significantly overqualified."
            )
        else:
            # Significantly underqualified: capability gap too large
            # Example: Junior for Principal role - cannot perform required duties
            score = 0.0
            rationale = (
                f"Consultant is {abs(difference)} levels below required ({consultant_level.value} vs "
                f"{required_level.value}). Significantly underqualified."
            )

        # Return structured result with score, rationale, and seniority details
        # level_difference is signed: positive=overqualified, negative=underqualified
        return {
            "score": score,
            "rationale": rationale,
            "details": {
                "required_seniority": required_level.value,
                "consultant_seniority": consultant_level.value,
                "level_difference": difference,  # Positive=over, Negative=under
            },
        }
    except Exception as e:
        log.error(
            "tool_error",
            tool="seniority_check",
            candidate_id=consultant.id,
            opportunity_id=opportunity.id,
            error=str(e),
            exc_info=True,
        )
        raise
