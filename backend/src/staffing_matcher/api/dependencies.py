"""FastAPI dependencies for dependency injection."""

from __future__ import annotations

import os
from functools import lru_cache

from staffing_matcher.agent.matcher import ConsultantMatcher
from staffing_matcher.core.llm_client import AnthropicClient
from staffing_matcher.connectors.json_file import JsonFileConnector
from staffing_matcher.core.settings import Settings, load_settings
from staffing_matcher.normaliser.alias_resolver import AliasResolver
from staffing_matcher.normaliser.consultant_normaliser import ConsultantNormaliser
from staffing_matcher.normaliser.hr_normaliser import HrNormaliser
from staffing_matcher.normaliser.opportunity_normaliser import OpportunityNormaliser


@lru_cache
def get_settings() -> Settings:
    """
    Get application settings (cached).

    Returns:
        Settings instance
    """
    return load_settings()


def get_alias_resolver(settings: Settings | None = None) -> AliasResolver:
    """
    Get alias resolver instance.

    Args:
        settings: Optional settings instance

    Returns:
        AliasResolver instance
    """
    if settings is None:
        settings = get_settings()
    return AliasResolver(settings.alias_map)


def get_opportunity_normaliser(settings: Settings | None = None) -> OpportunityNormaliser:
    """
    Get opportunity normaliser instance.

    Args:
        settings: Optional settings instance

    Returns:
        OpportunityNormaliser instance
    """
    alias_resolver = get_alias_resolver(settings)
    return OpportunityNormaliser(alias_resolver)


def get_consultant_normaliser(settings: Settings | None = None) -> ConsultantNormaliser:
    """
    Get consultant normaliser instance.

    Args:
        settings: Optional settings instance

    Returns:
        ConsultantNormaliser instance
    """
    alias_resolver = get_alias_resolver(settings)
    return ConsultantNormaliser(alias_resolver)


def get_hr_normaliser(settings: Settings | None = None) -> HrNormaliser:
    """
    Get HR normaliser instance.

    Args:
        settings: Optional settings instance

    Returns:
        HrNormaliser instance
    """
    alias_resolver = get_alias_resolver(settings)
    return HrNormaliser(alias_resolver)


def get_crm_connector(settings: Settings | None = None) -> JsonFileConnector:
    """
    Get CRM connector instance.

    Args:
        settings: Optional settings instance

    Returns:
        JsonFileConnector for CRM data
    """
    if settings is None:
        settings = get_settings()
    return JsonFileConnector(settings.data_sources.crm_file)


def get_engage_connector(settings: Settings | None = None) -> JsonFileConnector:
    """
    Get Engage connector instance.

    Args:
        settings: Optional settings instance

    Returns:
        JsonFileConnector for Engage data
    """
    if settings is None:
        settings = get_settings()
    return JsonFileConnector(settings.data_sources.engage_file)


def get_workday_connector(settings: Settings | None = None) -> JsonFileConnector:
    """
    Get Workday connector instance.

    Args:
        settings: Optional settings instance

    Returns:
        JsonFileConnector for Workday data
    """
    if settings is None:
        settings = get_settings()
    return JsonFileConnector(settings.data_sources.workday_file)


def get_matcher(settings: Settings | None = None) -> ConsultantMatcher:
    """
    Get consultant matcher instance.

    Args:
        settings: Optional settings instance

    Returns:
        ConsultantMatcher instance
    """
    if settings is None:
        settings = get_settings()

    config = {
        "scoring": {
            "weights": {
                "skill_match": settings.scoring.weights.skill_match,
                "seniority": settings.scoring.weights.seniority,
                "cert_match": settings.scoring.weights.cert_match,
                "availability": settings.scoring.weights.availability,
                "semantic": settings.scoring.weights.semantic,
            },
            "thresholds": {
                "min_skill_match": settings.scoring.thresholds.min_skill_match,
                "min_cert_match": settings.scoring.thresholds.min_cert_match,
                "availability_window_days": settings.scoring.thresholds.availability_window_days,
                "pre_filter_threshold": settings.scoring.thresholds.pre_filter_threshold,
                "min_skill_coverage": settings.scoring.thresholds.min_skill_coverage,
                "max_llm_candidates": settings.scoring.thresholds.max_llm_candidates,
                "llm_concurrency": settings.scoring.thresholds.llm_concurrency,
                "llm_timeout_seconds": settings.scoring.thresholds.llm_timeout_seconds,
            },
        },
        "llm": {
            "max_tokens": settings.llm.max_tokens,
            "temperature": settings.llm.temperature,
        },
        "langchain_tracing_v2": settings.langchain_tracing_v2,
        "env": settings.env,
    }

    # Create LLM client if API key is available
    api_key = os.getenv(settings.llm.api_key_env_var)
    if api_key:
        config["llm_client"] = AnthropicClient(
            api_key=api_key,
            model=settings.llm.model,
        )

    return ConsultantMatcher(config)
