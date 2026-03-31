"""Certification matching tool for consultant-opportunity matching."""

from __future__ import annotations

from typing import Any

from langsmith import traceable

from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import ConsultantProfile, HrRecord, Opportunity

log = get_logger(__name__)


@traceable(name="cert-match-tool", tags=["tool", "deterministic"])
def cert_match(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict[str, Any],
) -> dict[str, Any]:
    """
    Calculate certification match score using requirement coverage.

    ALGORITHM:
    Uses set intersection to calculate what percentage of required certifications the consultant holds.
    Formula: score = |required ∩ consultant| / |required|

    DATA MERGING STRATEGY:
    Certifications are sourced from TWO systems and merged as a union:
    1. Engage (consultant profile) - self-reported certifications
    2. Workday (HR record) - verified certifications from HR system

    JUSTIFICATION FOR UNION:
    - Engage may have recent certifications not yet in Workday
    - Workday may have historical certifications not in Engage
    - Taking the union ensures we don't miss valid certifications
    - Duplicates are automatically handled by set operations

    IMPLEMENTATION:
    Same precision-based approach as skill matching (not true Jaccard).
    We care if the consultant has the required certifications, not the total overlap.

    Args:
        opportunity: The opportunity being matched
        consultant: The consultant profile being evaluated
        hr_record: The HR record for the consultant
        config: Configuration dict containing thresholds

    Returns:
        dict with keys:
            - score: float between 0.0 and 1.0 (percentage of required certs matched)
            - rationale: str explaining the score with matched/missing certifications
            - details: dict with required, consultant, matched, and missing certifications
    """
    try:
        # Convert required certifications to set for efficient set operations
        required_certs = set(opportunity.required_certifications)

        # MERGE certifications from both Engage and Workday using set union (|)
        # This ensures we capture all certifications regardless of which system has them
        # Example: Engage=[AWS, PMP], Workday=[PMP, CISSP] → consultant_certs=[AWS, PMP, CISSP]
        consultant_certs = set(consultant.certifications) | set(hr_record.certifications)

        # Edge case: If no certifications are required, give perfect score
        # This handles opportunities where certifications are optional or not applicable
        if not required_certs:
            return {
                "score": 1.0,
                "rationale": "No certifications required",
                "details": {
                    "required_certifications": [],
                    "consultant_certifications": sorted(consultant_certs),
                    "matched_certifications": [],
                    "missing_certifications": [],
                },
            }

        # Set intersection: certifications that appear in both required and consultant sets
        matched_certs = required_certs & consultant_certs
        
        # Set difference: certifications required but not held by consultant
        missing_certs = required_certs - consultant_certs

        # Calculate precision: what percentage of required certifications does the consultant have?
        score = len(matched_certs) / len(required_certs)

        # Generate human-readable rationale based on score
        # Unlike skills, certifications are typically binary (have it or don't)
        if score == 1.0:
            rationale = f"All {len(required_certs)} required certifications present"
        elif score > 0.0:
            rationale = (
                f"Partial certification match: {len(matched_certs)}/{len(required_certs)} "
                f"certifications. Missing: {', '.join(sorted(missing_certs))}"
            )
        else:
            rationale = f"No required certifications. Missing: {', '.join(sorted(missing_certs))}"

        # Return structured result with score, rationale, and detailed breakdown
        # consultant_certifications includes merged data from both Engage and Workday
        return {
            "score": score,
            "rationale": rationale,
            "details": {
                "required_certifications": sorted(required_certs),
                "consultant_certifications": sorted(consultant_certs),  # Union of Engage + Workday
                "matched_certifications": sorted(matched_certs),
                "missing_certifications": sorted(missing_certs),
            },
        }
    except Exception as e:
        log.error(
            "tool_error",
            tool="cert_match",
            candidate_id=consultant.id,
            opportunity_id=opportunity.id,
            error=str(e),
            exc_info=True,
        )
        raise
