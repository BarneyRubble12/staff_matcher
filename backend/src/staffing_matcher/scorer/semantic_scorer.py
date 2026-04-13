"""Semantic scoring using LLM for qualitative alignment assessment."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader
from langsmith import traceable

from staffing_matcher.core.llm_client import LLMClient
from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import ConsultantProfile, DimensionScore, Opportunity

logger = get_logger(__name__)


class SemanticScorer:
    """
    LLM-based semantic scorer for consultant-opportunity alignment.

    Uses prompt templates to evaluate qualitative factors beyond deterministic scoring.
    """

    def __init__(
        self,
        llm_client: LLMClient,
        prompts_dir: str | Path | None = None,
        max_tokens: int = 300,
    ) -> None:
        """
        Initialize the semantic scorer.

        Args:
            llm_client: LLM client for making inference calls
            prompts_dir: Directory containing Jinja2 prompt templates
            max_tokens: Maximum tokens for LLM response (default: 300)
        """
        self.llm_client = llm_client
        self.max_tokens = max_tokens

        if prompts_dir is None:
            prompts_dir = Path(__file__).parent.parent.parent.parent / "prompts"
        else:
            prompts_dir = Path(prompts_dir)

        self.env = Environment(loader=FileSystemLoader(str(prompts_dir)))
        logger.info(f"Loaded prompt templates from {prompts_dir}")

    @traceable(name="semantic-scorer", tags=["scorer", "llm"])
    async def score(
        self,
        opportunity: Opportunity,
        consultant: ConsultantProfile,
        deterministic_scores: dict[str, DimensionScore],
    ) -> DimensionScore:
        """
        Calculate semantic alignment score using LLM asynchronously.

        Args:
            opportunity: The opportunity being matched
            consultant: The consultant being evaluated
            deterministic_scores: Scores from deterministic tools for context

        Returns:
            DimensionScore with semantic alignment assessment
        """
        logger.info(
            f"Calculating semantic score for consultant {consultant.id} "
            f"on opportunity {opportunity.id}"
        )

        try:
            # Render prompt from template
            template = self.env.get_template("semantic_alignment.j2")
            prompt = template.render(
                opportunity=opportunity,
                consultant=consultant,
                skill_score=deterministic_scores.get("skill_match"),
                cert_score=deterministic_scores.get("cert_match"),
                seniority_score=deterministic_scores.get("seniority"),
                availability_score=deterministic_scores.get("availability"),
            )

            # Call LLM asynchronously
            response = await self.llm_client.generate(
                prompt=prompt,
                max_tokens=self.max_tokens,
                temperature=0.3,
            )

            # Parse JSON response
            result = self._parse_llm_response(response)

            return DimensionScore(
                score=result["score"],
                rationale=result["rationale"],
                details={
                    "strengths": result.get("strengths", []),
                    "concerns": result.get("concerns", []),
                },
            )

        except Exception as e:
            logger.error(
                f"Error calculating semantic score for consultant {consultant.id}: {e}",
                exc_info=True,
            )
            # Return neutral score on error
            return DimensionScore(
                score=0.5,
                rationale=f"Unable to calculate semantic score due to error: {str(e)}",
                details={"error": str(e)},
            )

    def _parse_llm_response(self, response: str) -> dict[str, Any]:
        """
        Parse LLM response and extract JSON.

        Args:
            response: Raw LLM response text

        Returns:
            Parsed JSON object

        Raises:
            ValueError: If response cannot be parsed
        """
        # Try to find JSON in the response
        start_idx = response.find("{")
        end_idx = response.rfind("}") + 1

        if start_idx == -1 or end_idx == 0:
            raise ValueError("No JSON object found in LLM response")

        json_str = response[start_idx:end_idx]
        result = json.loads(json_str)

        # Validate required fields
        if "score" not in result or "rationale" not in result:
            raise ValueError("LLM response missing required fields (score, rationale)")

        # Ensure score is in valid range
        score = float(result["score"])
        if not 0.0 <= score <= 1.0:
            logger.warning(f"LLM returned score {score}, clamping to [0.0, 1.0]")
            result["score"] = max(0.0, min(1.0, score))

        return result

    async def score_batch(
        self,
        opportunity: Opportunity,
        consultants: list[ConsultantProfile],
        deterministic_scores_map: dict[str, dict[str, DimensionScore]],
    ) -> dict[str, DimensionScore]:
        """
        Calculate semantic scores for multiple consultants sequentially.
        
        Note: This will be replaced with parallel scoring in Deliverable 3.

        Args:
            opportunity: The opportunity being matched
            consultants: List of consultants to evaluate
            deterministic_scores_map: Map of consultant_id -> deterministic scores

        Returns:
            Map of consultant_id -> semantic DimensionScore
        """
        results: dict[str, DimensionScore] = {}

        for consultant in consultants:
            deterministic_scores = deterministic_scores_map.get(consultant.id, {})
            results[consultant.id] = await self.score(
                opportunity, consultant, deterministic_scores
            )

        return results
