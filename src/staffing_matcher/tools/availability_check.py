"""Availability checking tool for consultant-opportunity matching."""

from __future__ import annotations

from typing import Any

from langsmith import traceable

from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import (
    AvailabilityStatus,
    ConsultantProfile,
    HrRecord,
    Opportunity,
)

log = get_logger(__name__)


@traceable(name="availability-check-tool", tags=["tool", "deterministic"])
def availability_check(
    opportunity: Opportunity,
    consultant: ConsultantProfile,
    hr_record: HrRecord,
    config: dict[str, Any],
) -> dict[str, Any]:
    """
    Calculate availability score based on status and timing alignment.

    ALGORITHM:
    Evaluates consultant availability status and compares available_date against opportunity start_date.
    Uses a configurable time window (default: 14 days) to determine if timing is acceptable.

    SCORING LOGIC & BUSINESS JUSTIFICATION:
    - Available (status=AVAILABLE): 1.0
      → Consultant is immediately available, no constraints
      → Ideal scenario for staffing
    
    - Available Soon (status=AVAILABLE_SOON, date within window): 0.8
      → Consultant becomes available ≥14 days before start
      → Good scenario, allows time for onboarding/preparation
      → Slight penalty for not being immediately available
    
    - On Assignment (status=ON_ASSIGNMENT, ends before start): 0.6
      → Current project ends ≥14 days before opportunity start
      → Acceptable but risky (project may extend, consultant may be tired)
      → Lower score reflects transition risk
    
    - On Leave (status=ON_LEAVE, returns before start): 0.5
      → Returns from leave ≥14 days before start
      → Risky (may need ramp-up time, could extend leave)
      → Lowest acceptable score
    
    - Notice Period (status=NOTICE_PERIOD): 0.0
      → Consultant is leaving the firm, unavailable
      → Should be filtered out before reaching this tool
      → Zero score = automatic exclusion

    DATE CALCULATION:
    days_until_available = available_date - opportunity.start_date
    - Negative value = available BEFORE start (good)
    - Positive value = available AFTER start (bad)
    - Window check: days_until_available <= -window_days (e.g., <= -14)

    Args:
        opportunity: The opportunity being matched
        consultant: The consultant profile being evaluated (unused in this tool)
        hr_record: The HR record for the consultant
        config: Configuration dict containing availability_window_days

    Returns:
        dict with keys:
            - score: float between 0.0 and 1.0
            - rationale: str explaining the score with dates
            - details: dict with availability status, dates, and current assignment
    """
    try:
        # Extract availability information from HR record
        status = hr_record.availability_status
        available_date = hr_record.available_date
        
        # Get configurable time window (default: 14 days)
        # This defines how many days before start the consultant must be available
        window_days = (
            config.get("scoring", {}).get("thresholds", {}).get("availability_window_days", 14)
        )

        # CASE 1: Immediately available - perfect scenario
        if status == AvailabilityStatus.AVAILABLE:
            score = 1.0
            rationale = "Consultant is immediately available"
        
        # CASE 2: Notice period - consultant is leaving, exclude them
        elif status == AvailabilityStatus.NOTICE_PERIOD:
            score = 0.0
            rationale = "Consultant is in notice period and unavailable"
        # CASE 3: Available soon - check if timing works
        elif status == AvailabilityStatus.AVAILABLE_SOON:
            if available_date:
                # Calculate days between available_date and start_date
                # Negative = available before start (good), Positive = available after start (bad)
                days_until_available = (available_date - opportunity.start_date).days
                
                # Check if available at least 'window_days' before start
                # Example: start=2024-04-15, window=14, available=2024-03-30
                # days_until_available = -16, passes check (-16 <= -14)
                if days_until_available <= -window_days:
                    score = 0.8
                    rationale = (
                        f"Available {abs(days_until_available)} days before start "
                        f"({available_date.isoformat()})"
                    )
                else:
                    # Available too close to start date, risky
                    score = 0.3
                    rationale = (
                        f"Available only {abs(days_until_available)} days before start "
                        f"({available_date.isoformat()}), may be tight"
                    )
            else:
                # No date specified, cannot assess timing
                score = 0.0
                rationale = "Available Soon but no date specified"
        # CASE 4: On assignment - check when current project ends
        elif status == AvailabilityStatus.ON_ASSIGNMENT:
            if available_date:
                # available_date represents when current assignment ends
                days_until_available = (available_date - opportunity.start_date).days
                
                # Check if assignment ends with sufficient buffer before new start
                if days_until_available <= -window_days:
                    # Assignment ends well before new opportunity starts
                    score = 0.6
                    rationale = (
                        f"Current assignment ends {abs(days_until_available)} days before start "
                        f"({available_date.isoformat()})"
                    )
                else:
                    # Assignment ends too close to start, high risk of overlap or burnout
                    score = 0.2
                    rationale = (
                        f"Current assignment ends close to start date "
                        f"({available_date.isoformat()}), limited transition time"
                    )
            else:
                # No end date = indefinite assignment, cannot staff
                score = 0.0
                rationale = "On assignment with no end date specified"
        # CASE 5: On leave - check when they return
        elif status == AvailabilityStatus.ON_LEAVE:
            if available_date:
                # available_date represents when consultant returns from leave
                days_until_available = (available_date - opportunity.start_date).days
                
                # Check if return date allows sufficient ramp-up time
                if days_until_available <= -window_days:
                    # Returns well before start, time to get back up to speed
                    score = 0.5
                    rationale = (
                        f"Returns from leave {abs(days_until_available)} days before start "
                        f"({available_date.isoformat()})"
                    )
                else:
                    # Returns too close to start, may need ramp-up time
                    score = 0.1
                    rationale = (
                        f"Returns from leave close to start date "
                        f"({available_date.isoformat()}), may need ramp-up time"
                    )
            else:
                # No return date = indefinite leave, cannot staff
                score = 0.0
                rationale = "On leave with no return date specified"
        
        # CASE 6: Unknown status - treat as unavailable
        else:
            score = 0.0
            rationale = f"Unknown availability status: {status}"

        # Return structured result with score, rationale, and timing details
        # Details include both dates for transparency in decision-making
        return {
            "score": score,
            "rationale": rationale,
            "details": {
                "availability_status": status.value,
                "available_date": available_date.isoformat() if available_date else None,
                "opportunity_start_date": opportunity.start_date.isoformat(),
                "current_assignment": hr_record.current_assignment,
            },
        }
    except Exception as e:
        log.error(
            "tool_error",
            tool="availability_check",
            candidate_id=consultant.id,
            opportunity_id=opportunity.id,
            error=str(e),
            exc_info=True,
        )
        raise
