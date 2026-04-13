"""High-level matcher interface for running the matching pipeline."""

from __future__ import annotations

from staffing_matcher.agent.graph import create_matching_graph
from staffing_matcher.agent.state import GraphState
from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import ConsultantProfile, HrRecord, MatchResult, Opportunity

logger = get_logger(__name__)


class ConsultantMatcher:
    """
    High-level interface for matching consultants to opportunities.

    Orchestrates the LangGraph pipeline and provides a simple API.
    """

    def __init__(self, config: dict) -> None:
        """
        Initialize the matcher.

        Args:
            config: Configuration dictionary with scoring weights and thresholds
        """
        self.config = config
        self.graph = create_matching_graph()

    async def match(
        self,
        opportunity: Opportunity,
        consultants: list[ConsultantProfile],
        hr_records: list[HrRecord],
        max_results: int = 10,
    ) -> list[MatchResult]:
        """
        Match consultants to an opportunity asynchronously.

        Args:
            opportunity: The opportunity to match against
            consultants: List of consultant profiles to evaluate
            hr_records: List of HR records for the consultants
            max_results: Maximum number of results to return

        Returns:
            Ranked list of match results (up to max_results)
        """
        logger.info(f"Matching {len(consultants)} consultants to opportunity {opportunity.id}")

        # Build HR records lookup
        hr_records_dict = {hr.id: hr for hr in hr_records}

        # Initialize graph state
        initial_state: GraphState = {
            "opportunity": opportunity,
            "consultants": consultants,
            "hr_records": hr_records_dict,
            "config": self.config,
            "available_consultant_ids": [],
            "tool_results": {},
            "pre_filtered_candidates": [],
            "semantic_scores": {},
            "final_scores": {},
            "match_results": [],
        }

        # Run the graph with LangSmith metadata if tracing is enabled
        langchain_tracing = self.config.get("langchain_tracing_v2", False)
        if langchain_tracing:
            config = {
                "metadata": {
                    "opportunity_id": opportunity.id,
                    "opportunity_title": opportunity.role_title,
                    "client": opportunity.client,
                    "candidate_count": len(consultants),
                },
                "tags": ["matching-run", self.config.get("env", "local")],
            }
            final_state = await self.graph.ainvoke(initial_state, config=config)
        else:
            final_state = await self.graph.ainvoke(initial_state)

        # Return top N results
        results = final_state["match_results"][:max_results]

        logger.info(f"Returning {len(results)} match results")

        return results
