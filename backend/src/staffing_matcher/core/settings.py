"""Application settings and configuration management."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ScoringWeights(BaseModel):
    """Weights for scoring dimensions."""

    skill_match: float = Field(default=0.40, ge=0.0, le=1.0)
    seniority: float = Field(default=0.20, ge=0.0, le=1.0)
    cert_match: float = Field(default=0.15, ge=0.0, le=1.0)
    availability: float = Field(default=0.10, ge=0.0, le=1.0)
    semantic: float = Field(default=0.15, ge=0.0, le=1.0)

    @field_validator("*", mode="after")
    @classmethod
    def validate_weights_sum(cls, v: float, info: Any) -> float:
        """Validate that all weights are between 0 and 1."""
        return v

    def validate_sum(self) -> None:
        """Validate that all weights sum to 1.0."""
        total = (
            self.skill_match + self.seniority + self.cert_match + self.availability + self.semantic
        )
        if not (0.99 <= total <= 1.01):
            raise ValueError(f"Scoring weights must sum to 1.0, got {total}")


class ScoringThresholds(BaseModel):
    """Thresholds for scoring logic."""

    min_skill_match: float = Field(default=0.3, ge=0.0, le=1.0)
    min_cert_match: float = Field(default=0.0, ge=0.0, le=1.0)
    availability_window_days: int = Field(default=14, ge=0)
    pre_filter_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    min_skill_coverage: float = Field(default=0.30, ge=0.0, le=1.0)
    max_llm_candidates: int = Field(default=20, ge=1)
    llm_concurrency: int = Field(default=5, ge=1, le=50)
    llm_timeout_seconds: int = Field(default=15, ge=1)


class ScoringConfig(BaseModel):
    """Scoring configuration."""

    weights: ScoringWeights = Field(default_factory=ScoringWeights)
    thresholds: ScoringThresholds = Field(default_factory=ScoringThresholds)


class LLMConfig(BaseModel):
    """LLM client configuration."""

    provider: str = Field(default="anthropic")
    model: str = Field(default="claude-3-5-sonnet-20241022")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1000, ge=1)
    api_key_env_var: str = Field(default="ANTHROPIC_API_KEY")


class DataSourceConfig(BaseModel):
    """Data source configuration."""

    crm_file: str = Field(default="data/samples/crm_opportunities.json")
    engage_file: str = Field(default="data/samples/engage_consultant_profiles.json")
    workday_file: str = Field(default="data/samples/workday_hr_records.json")


class Settings(BaseSettings):
    """Application settings loaded from YAML and environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="STAFFING_MATCHER_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    scoring: ScoringConfig = Field(default_factory=ScoringConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    data_sources: DataSourceConfig = Field(default_factory=DataSourceConfig)
    alias_map: dict[str, list[str]] = Field(default_factory=dict)

    # Observability
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "staffing-matcher"
    env: str = "local"  # "local" | "production"

    @classmethod
    def from_yaml(cls, yaml_path: str | Path) -> Settings:
        """
        Load settings from a YAML file.

        Args:
            yaml_path: Path to the YAML configuration file

        Returns:
            Settings instance with loaded configuration
        """
        path = Path(yaml_path)
        if not path.exists():
            raise FileNotFoundError(f"Settings file not found: {yaml_path}")

        with open(path) as f:
            data = yaml.safe_load(f)

        settings = cls(**data)
        settings.scoring.weights.validate_sum()
        return settings


def load_settings(config_path: str | Path = "config/settings.yaml") -> Settings:
    """
    Load application settings.

    Args:
        config_path: Path to the YAML configuration file

    Returns:
        Settings instance
    """
    return Settings.from_yaml(config_path)
