"""Normaliser for CRM opportunity data."""

from __future__ import annotations

from datetime import date

from staffing_matcher.core.models import Opportunity, SeniorityLevel
from staffing_matcher.normaliser.alias_resolver import AliasResolver


class OpportunityNormaliser:
    """Normalises raw CRM opportunity data to Opportunity models."""

    def __init__(self, alias_resolver: AliasResolver) -> None:
        """
        Initialize the opportunity normaliser.

        Args:
            alias_resolver: Alias resolver for skills and certifications
        """
        self.alias_resolver = alias_resolver

    def normalise(self, raw_data: dict) -> Opportunity:
        """
        Normalise raw opportunity data to an Opportunity model.

        Args:
            raw_data: Raw dictionary from CRM connector

        Returns:
            Validated Opportunity model

        Raises:
            ValueError: If required fields are missing or invalid
        """
        required_skills = raw_data.get("required_skills", [])
        required_certs = raw_data.get("required_certifications", [])

        resolved_skills = self.alias_resolver.resolve_list(required_skills)
        resolved_certs = self.alias_resolver.resolve_list(required_certs)

        start_date_str = raw_data.get("start_date")
        if isinstance(start_date_str, str):
            start_date = date.fromisoformat(start_date_str)
        else:
            start_date = start_date_str

        return Opportunity(
            id=raw_data["id"],
            title=raw_data["title"],
            description=raw_data["description"],
            required_skills=resolved_skills,
            required_certifications=resolved_certs,
            required_seniority=SeniorityLevel(raw_data["required_seniority"]),
            region=raw_data["region"],
            start_date=start_date,
            urgency=raw_data["urgency"],
            headcount=raw_data.get("headcount", 1),
            client_name=raw_data.get("client_name"),
            industry=raw_data.get("industry"),
        )

    def normalise_batch(self, raw_data_list: list[dict]) -> list[Opportunity]:
        """
        Normalise a batch of raw opportunity data.

        Args:
            raw_data_list: List of raw dictionaries from CRM connector

        Returns:
            List of validated Opportunity models
        """
        return [self.normalise(raw_data) for raw_data in raw_data_list]
