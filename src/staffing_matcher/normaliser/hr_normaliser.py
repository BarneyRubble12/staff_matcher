"""Normaliser for Workday HR record data."""

from __future__ import annotations

from datetime import date

from staffing_matcher.core.models import AvailabilityStatus, HrRecord
from staffing_matcher.normaliser.alias_resolver import AliasResolver


class HrNormaliser:
    """Normalises raw Workday HR record data to HrRecord models."""

    def __init__(self, alias_resolver: AliasResolver) -> None:
        """
        Initialize the HR normaliser.

        Args:
            alias_resolver: Alias resolver for certifications
        """
        self.alias_resolver = alias_resolver

    def normalise(self, raw_data: dict) -> HrRecord:
        """
        Normalise raw HR record data to an HrRecord model.

        Args:
            raw_data: Raw dictionary from Workday connector

        Returns:
            Validated HrRecord model

        Raises:
            ValueError: If required fields are missing or invalid
        """
        certifications = raw_data.get("certifications", [])
        resolved_certs = self.alias_resolver.resolve_list(certifications)

        available_date_str = raw_data.get("available_date")
        if available_date_str:
            if isinstance(available_date_str, str):
                available_date = date.fromisoformat(available_date_str)
            else:
                available_date = available_date_str
        else:
            available_date = None

        return HrRecord(
            id=raw_data["id"],
            availability_status=AvailabilityStatus(raw_data["availability_status"]),
            available_date=available_date,
            current_assignment=raw_data.get("current_assignment"),
            region=raw_data["region"],
            billing_tier=raw_data["billing_tier"],
            certifications=resolved_certs,
        )

    def normalise_batch(self, raw_data_list: list[dict]) -> list[HrRecord]:
        """
        Normalise a batch of raw HR record data.

        Args:
            raw_data_list: List of raw dictionaries from Workday connector

        Returns:
            List of validated HrRecord models
        """
        return [self.normalise(raw_data) for raw_data in raw_data_list]
