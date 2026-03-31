"""Availability filtering logic for consultants."""

from __future__ import annotations

from datetime import timedelta

from staffing_matcher.core.models import AvailabilityStatus, HrRecord, Opportunity


class AvailabilityFilter:
    """
    Filters consultants based on availability status and timing.

    Implements the availability state machine:
    - Notice Period → EXCLUDED
    - On Leave → CONDITIONAL (check available_date)
    - On Assignment → CONDITIONAL (check available_date)
    - Available Soon → CONDITIONAL (check available_date)
    - Available → INCLUDED
    """

    def __init__(self, availability_window_days: int = 14) -> None:
        """
        Initialize the availability filter.

        Args:
            availability_window_days: Number of days before opportunity start
                                     to consider for conditional availability
        """
        self.availability_window_days = availability_window_days

    def is_available(self, hr_record: HrRecord, opportunity: Opportunity) -> bool:
        """
        Check if a consultant is available for an opportunity.

        Args:
            hr_record: HR record for the consultant
            opportunity: The opportunity to match against

        Returns:
            True if consultant should be included in matching, False otherwise
        """
        status = hr_record.availability_status

        if status == AvailabilityStatus.NOTICE_PERIOD:
            return False

        if status == AvailabilityStatus.AVAILABLE:
            return True

        if status in (
            AvailabilityStatus.AVAILABLE_SOON,
            AvailabilityStatus.ON_ASSIGNMENT,
            AvailabilityStatus.ON_LEAVE,
        ):
            return self._check_date_availability(hr_record, opportunity)

        return False

    def _check_date_availability(self, hr_record: HrRecord, opportunity: Opportunity) -> bool:
        """
        Check if consultant's available_date aligns with opportunity start.

        Args:
            hr_record: HR record for the consultant
            opportunity: The opportunity to match against

        Returns:
            True if available_date is before or at the window start
        """
        if not hr_record.available_date:
            return False

        earliest_acceptable_date = opportunity.start_date - timedelta(
            days=self.availability_window_days
        )

        return hr_record.available_date <= earliest_acceptable_date

    def filter_available(self, hr_records: list[HrRecord], opportunity: Opportunity) -> list[str]:
        """
        Filter HR records to get IDs of available consultants.

        Args:
            hr_records: List of HR records to filter
            opportunity: The opportunity to match against

        Returns:
            List of consultant IDs that are available
        """
        return [hr.id for hr in hr_records if self.is_available(hr, opportunity)]
