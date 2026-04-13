"""LangGraph state definition for the matching pipeline."""

from __future__ import annotations

from typing import TypedDict

from staffing_matcher.core.models import (
    ConsultantProfile,
    DimensionScore,
    HrRecord,
    MatchResult,
    Opportunity,
)


class GraphState(TypedDict):
    """
    Typed state for the LangGraph matching pipeline.

    This state is passed through all nodes in the graph and accumulates
    results as the pipeline progresses.
    """

    # Input data
    opportunity: Opportunity
    consultants: list[ConsultantProfile]
    hr_records: dict[str, HrRecord]  # consultant_id -> HrRecord
    config: dict

    # Intermediate results
    available_consultant_ids: list[str]  # After availability filtering
    tool_results: dict[str, dict[str, DimensionScore]]  # consultant_id -> {tool_name: result}
    pre_filtered_candidates: list[str]  # After pre-filter threshold and hard cap
    semantic_scores: dict[str, DimensionScore]  # consultant_id -> semantic score

    # Final results
    final_scores: dict[str, float]  # consultant_id -> weighted final score
    match_results: list[MatchResult]  # Ranked list of matches
