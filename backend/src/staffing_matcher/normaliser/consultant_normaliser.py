"""Normaliser for Engage consultant profile data."""

from __future__ import annotations

from staffing_matcher.core.models import ConsultantProfile, SeniorityLevel
from staffing_matcher.normaliser.alias_resolver import AliasResolver


class ConsultantNormaliser:
    """Normalises raw Engage consultant profile data to ConsultantProfile models."""

    def __init__(self, alias_resolver: AliasResolver) -> None:
        """
        Initialize the consultant normaliser.

        Args:
            alias_resolver: Alias resolver for skills and certifications
        """
        self.alias_resolver = alias_resolver

    def normalise(self, raw_data: dict) -> ConsultantProfile:
        """
        Normalise raw consultant profile data to a ConsultantProfile model.

        Args:
            raw_data: Raw dictionary from Engage connector

        Returns:
            Validated ConsultantProfile model

        Raises:
            ValueError: If required fields are missing or invalid
        """
        skills = raw_data.get("skills", [])
        certifications = raw_data.get("certifications", [])

        resolved_skills = self.alias_resolver.resolve_list(skills)
        resolved_certs = self.alias_resolver.resolve_list(certifications)

        return ConsultantProfile(
            id=raw_data["id"],
            name=raw_data["name"],
            email=raw_data["email"],
            skills=resolved_skills,
            certifications=resolved_certs,
            seniority=SeniorityLevel(raw_data["seniority"]),
            bio=raw_data.get("bio", ""),
            project_history=raw_data.get("project_history", []),
            industries=raw_data.get("industries", []),
            years_experience=raw_data["years_experience"],
        )

    def normalise_batch(self, raw_data_list: list[dict]) -> list[ConsultantProfile]:
        """
        Normalise a batch of raw consultant profile data.

        Args:
            raw_data_list: List of raw dictionaries from Engage connector

        Returns:
            List of validated ConsultantProfile models
        """
        return [self.normalise(raw_data) for raw_data in raw_data_list]
