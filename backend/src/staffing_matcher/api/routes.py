"""API routes for matching endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException

from staffing_matcher.agent.matcher import ConsultantMatcher
from staffing_matcher.api.dependencies import (
    get_consultant_normaliser,
    get_crm_connector,
    get_engage_connector,
    get_hr_normaliser,
    get_matcher,
    get_opportunity_normaliser,
    get_settings,
    get_workday_connector,
)
from staffing_matcher.connectors.json_file import JsonFileConnector
from staffing_matcher.core.models import MatchResponse, Opportunity
from staffing_matcher.core.settings import Settings
from staffing_matcher.normaliser.consultant_normaliser import ConsultantNormaliser
from staffing_matcher.normaliser.hr_normaliser import HrNormaliser
from staffing_matcher.normaliser.opportunity_normaliser import OpportunityNormaliser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["matching"])


@router.get("/opportunities", response_model=list[Opportunity])
async def list_opportunities(
    crm_connector: JsonFileConnector = Depends(get_crm_connector),
    opp_normaliser: OpportunityNormaliser = Depends(get_opportunity_normaliser),
) -> list[Opportunity]:
    """
    List all opportunities.

    Args:
        crm_connector: CRM data connector
        opp_normaliser: Opportunity normaliser

    Returns:
        List of Opportunity objects

    Raises:
        HTTPException: If errors occur during loading
    """
    logger.info("Listing all opportunities")

    try:
        raw_opportunities = crm_connector.load()
        opportunities = opp_normaliser.normalise_batch(raw_opportunities)
        logger.info(f"Loaded {len(opportunities)} opportunities")
        return opportunities
    except Exception as e:
        logger.error(f"Error listing opportunities: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}") from e


@router.get("/match/all", response_model=list[MatchResponse])
async def match_all_opportunities(
    max_results: int = 10,
    settings: Settings = Depends(get_settings),
    crm_connector: JsonFileConnector = Depends(get_crm_connector),
    engage_connector: JsonFileConnector = Depends(get_engage_connector),
    workday_connector: JsonFileConnector = Depends(get_workday_connector),
    opp_normaliser: OpportunityNormaliser = Depends(get_opportunity_normaliser),
    consultant_normaliser: ConsultantNormaliser = Depends(get_consultant_normaliser),
    hr_normaliser: HrNormaliser = Depends(get_hr_normaliser),
    matcher: ConsultantMatcher = Depends(get_matcher),
) -> list[MatchResponse]:
    """
    Match consultants to all opportunities.

    Args:
        max_results: Maximum number of results to return per opportunity (default: 10)
        settings: Application settings
        crm_connector: CRM data connector
        engage_connector: Engage data connector
        workday_connector: Workday data connector
        opp_normaliser: Opportunity normaliser
        consultant_normaliser: Consultant normaliser
        hr_normaliser: HR normaliser
        matcher: Consultant matcher

    Returns:
        List of MatchResponse objects, one per opportunity

    Raises:
        HTTPException: If errors occur during matching
    """
    logger.info("Matching request for all opportunities")

    try:
        # Load and normalize data
        raw_opportunities = crm_connector.load()
        opportunities = opp_normaliser.normalise_batch(raw_opportunities)

        raw_consultants = engage_connector.load()
        consultants = consultant_normaliser.normalise_batch(raw_consultants)

        raw_hr_records = workday_connector.load()
        hr_records = hr_normaliser.normalise_batch(raw_hr_records)

        # Match each opportunity
        responses: list[MatchResponse] = []

        for opportunity in opportunities:
            matches = matcher.match(
                opportunity=opportunity,
                consultants=consultants,
                hr_records=hr_records,
                max_results=max_results,
            )

            responses.append(
                MatchResponse(
                    opportunity_id=opportunity.id,
                    matches=matches,
                    total_candidates_evaluated=len(consultants),
                )
            )

        logger.info(f"Matched {len(opportunities)} opportunities")

        return responses

    except Exception as e:
        logger.error(f"Error matching all opportunities: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}") from e


@router.get("/match/{opportunity_id}", response_model=MatchResponse)
async def match_opportunity(
    opportunity_id: str,
    max_results: int = 10,
    settings: Settings = Depends(get_settings),
    crm_connector: JsonFileConnector = Depends(get_crm_connector),
    engage_connector: JsonFileConnector = Depends(get_engage_connector),
    workday_connector: JsonFileConnector = Depends(get_workday_connector),
    opp_normaliser: OpportunityNormaliser = Depends(get_opportunity_normaliser),
    consultant_normaliser: ConsultantNormaliser = Depends(get_consultant_normaliser),
    hr_normaliser: HrNormaliser = Depends(get_hr_normaliser),
    matcher: ConsultantMatcher = Depends(get_matcher),
) -> MatchResponse:
    """
    Match consultants to a specific opportunity.

    Args:
        opportunity_id: ID of the opportunity to match
        max_results: Maximum number of results to return (default: 10)
        settings: Application settings
        crm_connector: CRM data connector
        engage_connector: Engage data connector
        workday_connector: Workday data connector
        opp_normaliser: Opportunity normaliser
        consultant_normaliser: Consultant normaliser
        hr_normaliser: HR normaliser
        matcher: Consultant matcher

    Returns:
        MatchResponse with ranked consultant matches

    Raises:
        HTTPException: If opportunity not found or other errors occur
    """
    logger.info(f"Matching request for opportunity {opportunity_id}")

    try:
        # Load and normalize data
        raw_opportunities = crm_connector.load()
        opportunities = opp_normaliser.normalise_batch(raw_opportunities)

        # Find the requested opportunity
        opportunity = next((opp for opp in opportunities if opp.id == opportunity_id), None)
        if not opportunity:
            raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")

        # Load and normalize consultant data
        raw_consultants = engage_connector.load()
        consultants = consultant_normaliser.normalise_batch(raw_consultants)

        # Load and normalize HR data
        raw_hr_records = workday_connector.load()
        hr_records = hr_normaliser.normalise_batch(raw_hr_records)

        # Run matching
        matches = matcher.match(
            opportunity=opportunity,
            consultants=consultants,
            hr_records=hr_records,
            max_results=max_results,
        )

        logger.info(f"Found {len(matches)} matches for opportunity {opportunity_id}")

        return MatchResponse(
            opportunity_id=opportunity_id,
            matches=matches,
            total_candidates_evaluated=len(consultants),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error matching opportunity {opportunity_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}") from e
