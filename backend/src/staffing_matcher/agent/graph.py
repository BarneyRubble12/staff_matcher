"""LangGraph graph definition for the matching pipeline."""

from __future__ import annotations

import asyncio
import time

from langgraph.graph import END, StateGraph

from staffing_matcher.agent.state import GraphState
from staffing_matcher.core.logging import get_logger
from staffing_matcher.core.models import DimensionScore, MatchResult
from staffing_matcher.normaliser.availability_filter import AvailabilityFilter
from staffing_matcher.scorer.semantic_scorer import SemanticScorer
from staffing_matcher.core.settings import ScoringWeights
from staffing_matcher.tools.availability_check import availability_check
from staffing_matcher.tools.cert_match import cert_match
from staffing_matcher.tools.scoring import combined_deterministic_score
from staffing_matcher.tools.seniority_check import seniority_check
from staffing_matcher.tools.skill_match import skill_match

logger = get_logger(__name__)


def filter_availability_node(state: GraphState) -> GraphState:
    """
    NODE 1: Filter consultants by availability status (pre-screening step).

    PURPOSE:
    Exclude consultants who cannot start the opportunity on time, reducing the candidate pool
    before running expensive scoring operations.

    LOGIC:
    Uses AvailabilityFilter to implement a state machine:
    - Notice Period → EXCLUDED (consultant is leaving)
    - Available → INCLUDED (immediately available)
    - Available Soon / On Assignment / On Leave → CONDITIONAL (check available_date)

    PERFORMANCE OPTIMIZATION:
    By filtering early, we avoid running 4 deterministic tools + LLM scoring on unavailable
    consultants, significantly reducing API costs and latency.

    Args:
        state: Current graph state containing opportunity, hr_records, and config

    Returns:
        Updated state with available_consultant_ids list populated
    """
    logger.info(f"Filtering availability for opportunity {state['opportunity'].id}")

    # Extract data from state
    opportunity = state["opportunity"]
    hr_records = list(state["hr_records"].values())
    config = state["config"]

    # Get configurable time window (default: 14 days before opportunity start)
    window_days = (
        config.get("scoring", {}).get("thresholds", {}).get("availability_window_days", 14)
    )

    # Create filter instance and apply availability state machine
    availability_filter = AvailabilityFilter(availability_window_days=window_days)
    available_ids = availability_filter.filter_available(hr_records, opportunity)

    logger.info(f"Filtered {len(available_ids)} available consultants from {len(hr_records)} total")

    # Update state with filtered consultant IDs (next node will only process these)
    state["available_consultant_ids"] = available_ids
    return state


def run_deterministic_tools_node(state: GraphState) -> GraphState:
    """
    NODE 2: Run all deterministic (rule-based) scoring tools for each available consultant.

    PURPOSE:
    Calculate objective, quantifiable scores for skills, certifications, seniority, and availability.
    These scores are deterministic (same inputs → same outputs) and require no LLM calls.

    TOOLS EXECUTED (in parallel for each consultant):
    1. skill_match: Requirement coverage (% of required skills possessed)
    2. cert_match: Certification coverage (% of required certs held)
    3. seniority_check: Hierarchical comparison (exact match, over/underqualified)
    4. availability_check: Timing alignment (available before start date?)

    DESIGN DECISION:
    Tools are pure functions with no side effects, making them independently testable
    and composable. Each returns {score, rationale, details} for explainability.

    Args:
        state: Current graph state with available_consultant_ids from previous node

    Returns:
        Updated state with tool_results dict: consultant_id → {tool_name: DimensionScore}
    """
    logger.info("Running deterministic tools")

    # Extract data from state
    opportunity = state["opportunity"]
    consultants = {c.id: c for c in state["consultants"]}
    hr_records = state["hr_records"]
    config = state["config"]
    available_ids = state["available_consultant_ids"]  # Only process filtered consultants

    # Initialize results dictionary: consultant_id → {tool_name: DimensionScore}
    tool_results: dict[str, dict[str, DimensionScore]] = {}

    # Process each available consultant
    for consultant_id in available_ids:
        # Safety check: ensure consultant profile exists
        if consultant_id not in consultants:
            logger.warning(f"Consultant {consultant_id} not found in profiles")
            continue

        consultant = consultants[consultant_id]
        hr_record = hr_records[consultant_id]

        # Execute all 4 deterministic tools
        # These are pure functions: same inputs always produce same outputs
        skill_result = skill_match(opportunity, consultant, hr_record, config)
        cert_result = cert_match(opportunity, consultant, hr_record, config)
        seniority_result = seniority_check(opportunity, consultant, hr_record, config)
        avail_result = availability_check(opportunity, consultant, hr_record, config)

        # Convert tool outputs to DimensionScore objects and store in state
        # DimensionScore provides structured format: score (float), rationale (str), details (dict)
        tool_results[consultant_id] = {
            "skill_match": DimensionScore(
                score=skill_result["score"],
                rationale=skill_result["rationale"],
                details=skill_result["details"],
            ),
            "cert_match": DimensionScore(
                score=cert_result["score"],
                rationale=cert_result["rationale"],
                details=cert_result["details"],
            ),
            "seniority": DimensionScore(
                score=seniority_result["score"],
                rationale=seniority_result["rationale"],
                details=seniority_result["details"],
            ),
            "availability": DimensionScore(
                score=avail_result["score"],
                rationale=avail_result["rationale"],
                details=avail_result["details"],
            ),
        }

    logger.info(f"Completed deterministic scoring for {len(tool_results)} consultants")

    # Update state with tool results (next node will use these for semantic scoring context)
    state["tool_results"] = tool_results
    return state


def apply_pre_filter_node(state: GraphState) -> GraphState:
    """
    NODE 2.5: Apply pre-filter threshold and hard cap to reduce LLM candidates.

    PURPOSE:
    Filter consultants based on combined deterministic score before expensive LLM calls.
    This is the primary cost control mechanism - most consultants are excluded here.

    FILTERING LOGIC:
    1. Calculate combined deterministic score for each consultant
    2. Apply minimum skill coverage threshold (hard requirement)
    3. Apply combined score threshold
    4. Sort by combined score descending
    5. Take top N candidates (hard cap)

    PERFORMANCE IMPACT:
    With 1000 consultants, this typically reduces LLM candidates from 1000 to 15-30,
    cutting API costs by 95%+ and reducing latency from minutes to seconds.

    Args:
        state: Current graph state with tool_results from previous node

    Returns:
        Updated state with pre_filtered_candidates list
    """
    logger.info("Applying pre-filter threshold and hard cap")

    tool_results = state["tool_results"]
    config = state["config"]

    # Load thresholds from config
    thresholds = config.get("scoring", {}).get("thresholds", {})
    pre_filter_threshold = thresholds.get("pre_filter_threshold", 0.45)
    min_skill_coverage = thresholds.get("min_skill_coverage", 0.30)
    max_llm_candidates = thresholds.get("max_llm_candidates", 20)

    # Load weights for combined score calculation
    weights_dict = config.get("scoring", {}).get("weights", {})
    weights = ScoringWeights(
        skill_match=weights_dict.get("skill_match", 0.40),
        seniority=weights_dict.get("seniority", 0.20),
        cert_match=weights_dict.get("cert_match", 0.15),
        availability=weights_dict.get("availability", 0.10),
        semantic=weights_dict.get("semantic", 0.15),
    )

    # Calculate combined deterministic scores and filter
    candidates_with_scores: list[tuple[str, float]] = []

    for consultant_id, results in tool_results.items():
        skill_score = results["skill_match"].score
        seniority_score = results["seniority"].score
        cert_score = results["cert_match"].score
        avail_score = results["availability"].score

        # Hard requirement: minimum skill coverage
        if skill_score < min_skill_coverage:
            logger.debug(
                f"Consultant {consultant_id} excluded: skill coverage {skill_score:.2f} "
                f"< {min_skill_coverage:.2f}"
            )
            continue

        # Calculate combined deterministic score
        combined_score = combined_deterministic_score(
            skill_score=skill_score,
            seniority_score=seniority_score,
            cert_score=cert_score,
            availability_score=avail_score,
            weights=weights,
        )

        # Apply threshold filter
        if combined_score >= pre_filter_threshold:
            candidates_with_scores.append((consultant_id, combined_score))

    # Sort by combined score descending and apply hard cap
    candidates_with_scores.sort(key=lambda x: x[1], reverse=True)
    pre_filtered = [cid for cid, _ in candidates_with_scores[:max_llm_candidates]]

    logger.info(
        f"Pre-filter complete: {len(pre_filtered)} of {len(tool_results)} consultants "
        f"passed (threshold={pre_filter_threshold:.2f}, cap={max_llm_candidates})"
    )

    state["pre_filtered_candidates"] = pre_filtered
    return state


async def run_semantic_scoring_node(state: GraphState) -> GraphState:
    """
    NODE 3: Run semantic scoring using LLM for qualitative alignment assessment.

    PURPOSE:
    Evaluate soft factors that deterministic tools cannot capture:
    - Cultural fit and communication style
    - Industry experience relevance
    - Project complexity alignment
    - Leadership and collaboration indicators

    IMPLEMENTATION:
    Uses SemanticScorer with Claude/OpenAI to analyze free-text opportunity descriptions
    and consultant bios/project histories. Provides deterministic scores as context to LLM.

    FALLBACK STRATEGY:
    If LLM client is unavailable or API call fails, falls back to averaging deterministic
    scores. This ensures the pipeline never fails completely due to LLM issues.

    COST CONSIDERATION:
    This is the most expensive node (LLM API calls). We only run it on pre-filtered
    candidates, minimizing unnecessary API costs.

    Args:
        state: Current graph state with pre_filtered_candidates from previous node

    Returns:
        Updated state with semantic_scores dict: consultant_id → DimensionScore
    """
    logger.info("Running semantic scoring")

    opportunity = state["opportunity"]
    consultants = {c.id: c for c in state["consultants"]}
    tool_results = state["tool_results"]
    pre_filtered_candidates = state["pre_filtered_candidates"]
    config = state["config"]

    # Check if LLM client was injected into config (see dependencies.py)
    # If ANTHROPIC_API_KEY is not set, llm_client will be None
    llm_client = config.get("llm_client")
    semantic_scores: dict[str, DimensionScore] = {}

    # PRIMARY PATH: Use LLM for semantic scoring with parallel execution
    if llm_client:
        try:
            # Get max_tokens from config (optimized for prompt efficiency)
            max_tokens = config.get("llm", {}).get("max_tokens", 300)
            
            # Create semantic scorer with LLM client
            scorer = SemanticScorer(llm_client, max_tokens=max_tokens)
            
            # Build list of consultants to score (only pre-filtered candidates)
            # This is the key optimization - we only score top candidates by deterministic score
            available_consultants = [
                consultants[cid] for cid in pre_filtered_candidates if cid in consultants
            ]
            
            if not available_consultants:
                logger.info("No candidates to score after pre-filter")
                semantic_scores = {}
            else:
                # Get concurrency settings
                thresholds = config.get("scoring", {}).get("thresholds", {})
                llm_concurrency = thresholds.get("llm_concurrency", 5)
                llm_timeout = thresholds.get("llm_timeout_seconds", 15)
                
                # Create semaphore to limit concurrent API calls
                semaphore = asyncio.Semaphore(llm_concurrency)
                
                async def score_one(consultant):
                    """Score a single consultant with semaphore and timeout."""
                    async with semaphore:
                        try:
                            async with asyncio.timeout(llm_timeout):
                                deterministic_scores = tool_results.get(consultant.id, {})
                                score = await scorer.score(
                                    opportunity=opportunity,
                                    consultant=consultant,
                                    deterministic_scores=deterministic_scores,
                                )
                                return consultant.id, score
                        except TimeoutError:
                            logger.warning(
                                "llm_scoring_timeout",
                                candidate_id=consultant.id,
                                opportunity_id=opportunity.id,
                                timeout_seconds=llm_timeout,
                            )
                            return consultant.id, DimensionScore(
                                score=0.0,
                                rationale="Scoring timed out",
                                details={},
                            )
                        except Exception as e:
                            logger.error(
                                "llm_scoring_error",
                                candidate_id=consultant.id,
                                opportunity_id=opportunity.id,
                                error=str(e),
                                exc_info=True,
                            )
                            return consultant.id, DimensionScore(
                                score=0.0,
                                rationale=f"Scoring error: {str(e)}",
                                details={"error": str(e)},
                            )
                
                # Execute all scoring tasks in parallel with timing
                start = time.monotonic()
                results = await asyncio.gather(*[score_one(c) for c in available_consultants])
                elapsed = time.monotonic() - start
                
                # Convert results list to dict
                semantic_scores = dict(results)
                
                logger.info(
                    "parallel_scoring_complete",
                    opportunity_id=opportunity.id,
                    total_candidates=len(available_consultants),
                    scored=len(semantic_scores),
                    elapsed_seconds=round(elapsed, 2),
                    avg_seconds_per_candidate=round(elapsed / len(available_consultants), 2) if available_consultants else 0,
                    concurrency=llm_concurrency,
                )
        except Exception as e:
            # LLM call failed (API error, timeout, etc.) - fall back to deterministic average
            logger.warning(f"Semantic scoring failed, using fallback: {e}")
            llm_client = None

    # FALLBACK PATH: Average deterministic scores if LLM unavailable
    # This ensures pipeline never fails completely due to LLM issues
    if not llm_client:
        logger.info("Using fallback semantic scoring (average of deterministic scores)")
        # Only score pre-filtered candidates even in fallback mode
        for consultant_id in pre_filtered_candidates:
            if consultant_id in tool_results:
                results = tool_results[consultant_id]
                # Calculate simple average of skill, cert, and seniority scores
                # (Availability excluded as it's already factored into filtering)
                avg_score = (
                    results["skill_match"].score
                    + results["cert_match"].score
                    + results["seniority"].score
                ) / 3
                semantic_scores[consultant_id] = DimensionScore(
                    score=avg_score,
                    rationale="Fallback semantic score (LLM not available)",
                    details={},
                )

    state["semantic_scores"] = semantic_scores
    return state


def calculate_final_scores_node(state: GraphState) -> GraphState:
    """
    NODE 4: Calculate weighted final scores by combining all dimension scores.

    PURPOSE:
    Aggregate the 5 dimension scores (skill, seniority, cert, availability, semantic)
    into a single final score using configurable weights.

    FORMULA:
    final_score = (skill × 0.40) + (seniority × 0.20) + (cert × 0.15) + 
                  (availability × 0.10) + (semantic × 0.15)

    DESIGN DECISION:
    Weights are loaded from config (settings.yaml), not hardcoded, allowing business
    users to adjust the scoring model without code changes.

    WEIGHT RATIONALE:
    - Skill (40%): Most important - can they do the work?
    - Seniority (20%): Second most important - right experience level?
    - Certification (15%): Important for client requirements
    - Semantic (15%): Qualitative fit matters
    - Availability (10%): Least weight since already pre-filtered

    Args:
        state: Current graph state with tool_results and semantic_scores

    Returns:
        Updated state with final_scores dict: consultant_id → float (0.0-1.0)
    """
    logger.info("Calculating final scores")

    # Extract data from state
    tool_results = state["tool_results"]
    semantic_scores = state["semantic_scores"]
    config = state["config"]

    # Load configurable weights from settings.yaml
    # Defaults match the values in config if not specified
    weights = config.get("scoring", {}).get("weights", {})
    skill_weight = weights.get("skill_match", 0.40)
    seniority_weight = weights.get("seniority", 0.20)
    cert_weight = weights.get("cert_match", 0.15)
    avail_weight = weights.get("availability", 0.10)
    semantic_weight = weights.get("semantic", 0.15)

    # Initialize final scores dictionary
    final_scores: dict[str, float] = {}

    # Calculate weighted score for each consultant
    for consultant_id, results in tool_results.items():
        # Extract individual dimension scores from deterministic tools
        skill_score = results["skill_match"].score
        cert_score = results["cert_match"].score
        seniority_score = results["seniority"].score
        avail_score = results["availability"].score

        # Get semantic score (default to 0.5 if missing, though this shouldn't happen)
        semantic_score = semantic_scores.get(consultant_id, DimensionScore(score=0.5, rationale="", details={})).score

        # Calculate weighted final score using configured weights
        # This is a simple linear combination: Σ(score_i × weight_i)
        final_score = (
            skill_score * skill_weight
            + seniority_score * seniority_weight
            + cert_score * cert_weight
            + avail_score * avail_weight
            + semantic_score * semantic_weight
        )

        # Store final score (will be used for ranking in next node)
        final_scores[consultant_id] = final_score

    logger.info(f"Calculated final scores for {len(final_scores)} consultants")

    state["final_scores"] = final_scores
    return state


def rank_and_build_results_node(state: GraphState) -> GraphState:
    """
    NODE 5: Rank consultants by final score and build rich MatchResult objects.

    PURPOSE:
    Sort consultants by final score (descending) and construct detailed result objects
    containing all scores, rationales, gaps, and metadata for each match.

    OUTPUT STRUCTURE:
    Each MatchResult includes:
    - Final score and all dimension scores
    - Overall rationale (concatenated from all tools)
    - Gaps (missing skills and certifications)
    - Availability information
    - Consultant metadata

    OBSERVABILITY:
    Logs each candidate's scores to structured logs for analysis and debugging.
    Low-scoring candidates (<0.3) are logged at WARNING level for visibility.

    Args:
        state: Current graph state with final_scores from previous node

    Returns:
        Updated state with match_results list (sorted by score, descending)
    """
    logger.info("Ranking consultants and building results")

    opportunity = state["opportunity"]
    consultants = {c.id: c for c in state["consultants"]}
    hr_records = state["hr_records"]
    tool_results = state["tool_results"]
    semantic_scores = state["semantic_scores"]
    final_scores = state["final_scores"]

    # Sort consultants by final score (descending)
    ranked_ids = sorted(final_scores.keys(), key=lambda cid: final_scores[cid], reverse=True)

    match_results: list[MatchResult] = []

    for consultant_id in ranked_ids:
        consultant = consultants[consultant_id]
        hr_record = hr_records[consultant_id]
        score = final_scores[consultant_id]
        dimension_scores = tool_results[consultant_id]
        semantic_score = semantic_scores.get(consultant_id)

        # Build overall rationale
        skill_rationale = dimension_scores["skill_match"].rationale
        cert_rationale = dimension_scores["cert_match"].rationale
        seniority_rationale = dimension_scores["seniority"].rationale
        avail_rationale = dimension_scores["availability"].rationale
        semantic_rationale = semantic_score.rationale if semantic_score else ""

        overall_rationale = (
            f"Match score: {score:.2f}. {skill_rationale} {seniority_rationale} "
            f"{cert_rationale} {avail_rationale}"
        )
        if semantic_rationale:
            overall_rationale += f" {semantic_rationale}"

        # Collect gaps (missing skills and certifications)
        gaps: list[str] = []
        skill_details = dimension_scores["skill_match"].details
        if "missing_skills" in skill_details and skill_details["missing_skills"]:
            gaps.extend([f"Missing skill: {s}" for s in skill_details["missing_skills"]])

        cert_details = dimension_scores["cert_match"].details
        if "missing_certifications" in cert_details and cert_details["missing_certifications"]:
            gaps.extend(
                [f"Missing certification: {c}" for c in cert_details["missing_certifications"]]
            )

        # Build dimension scores dict
        all_dimension_scores = {
            "skill_match": dimension_scores["skill_match"],
            "cert_match": dimension_scores["cert_match"],
            "seniority": dimension_scores["seniority"],
            "availability": dimension_scores["availability"],
        }
        if semantic_score:
            all_dimension_scores["semantic"] = semantic_score

        match_result = MatchResult(
            consultant_id=consultant.id,
            consultant_name=consultant.name,
            opportunity_id=opportunity.id,
            final_score=score,
            dimension_scores=all_dimension_scores,
            overall_rationale=overall_rationale,
            gaps=gaps,
            availability_status=hr_record.availability_status,
            available_date=hr_record.available_date,
        )

        match_results.append(match_result)

        # Log candidate scoring results
        log_level = "warning" if score < 0.3 else "info"
        log_method = logger.warning if score < 0.3 else logger.info
        log_method(
            "candidate_scored",
            opportunity_id=opportunity.id,
            candidate_id=consultant.id,
            final_score=round(score, 3),
            skill_score=round(dimension_scores["skill_match"].score, 3),
            seniority_score=round(dimension_scores["seniority"].score, 3),
            cert_score=round(dimension_scores["cert_match"].score, 3),
            availability_score=round(dimension_scores["availability"].score, 3),
            semantic_score=round(semantic_score.score, 3) if semantic_score else 0.0,
            available_date=hr_record.available_date.isoformat() if hr_record.available_date else None,
            seniority_match=(dimension_scores["seniority"].score == 1.0),
        )

    logger.info(f"Built {len(match_results)} match results")

    state["match_results"] = match_results
    return state


def create_matching_graph() -> StateGraph:
    """
    Create the LangGraph state machine for consultant matching.

    Returns:
        Compiled StateGraph ready for execution
    """
    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("filter_availability", filter_availability_node)
    workflow.add_node("run_tools", run_deterministic_tools_node)
    workflow.add_node("pre_filter", apply_pre_filter_node)
    workflow.add_node("semantic_scoring", run_semantic_scoring_node)
    workflow.add_node("calculate_scores", calculate_final_scores_node)
    workflow.add_node("rank_results", rank_and_build_results_node)

    # Define edges
    workflow.set_entry_point("filter_availability")
    workflow.add_edge("filter_availability", "run_tools")
    workflow.add_edge("run_tools", "pre_filter")
    workflow.add_edge("pre_filter", "semantic_scoring")
    workflow.add_edge("semantic_scoring", "calculate_scores")
    workflow.add_edge("calculate_scores", "rank_results")
    workflow.add_edge("rank_results", END)

    return workflow.compile()
