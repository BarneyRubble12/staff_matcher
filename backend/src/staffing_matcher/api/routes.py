"""API routes for matching endpoints."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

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
from staffing_matcher.core import job_store
from staffing_matcher.core.job_store import JobStatus as JobStoreStatus
from staffing_matcher.core.models import (
    JobStatus,
    JobStatusResponse,
    JobSubmittedResponse,
    MatchResponse,
    Opportunity,
)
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
            matches = await matcher.match(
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


@router.get("/match/{opportunity_id}", response_model=MatchResponse, deprecated=True)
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
    DEPRECATED: Use POST /match/{opportunity_id}/submit instead.

    This endpoint blocks until all scoring is complete and will be removed
    in a future version. For better UX, use the async submit + poll pattern.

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
        matches = await matcher.match(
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


async def run_match_job(
    job_id: str,
    opportunity_id: str,
    max_results: int,
    crm_connector: JsonFileConnector,
    engage_connector: JsonFileConnector,
    workday_connector: JsonFileConnector,
    opp_normaliser: OpportunityNormaliser,
    consultant_normaliser: ConsultantNormaliser,
    hr_normaliser: HrNormaliser,
    matcher: ConsultantMatcher,
) -> None:
    """
    Background task to run matching job.

    Args:
        job_id: Job ID to update
        opportunity_id: Opportunity to match
        max_results: Maximum results to return
        crm_connector: CRM data connector
        engage_connector: Engage data connector
        workday_connector: Workday data connector
        opp_normaliser: Opportunity normaliser
        consultant_normaliser: Consultant normaliser
        hr_normaliser: HR normaliser
        matcher: Consultant matcher
    """
    await job_store.update_job(job_id, status=JobStoreStatus.RUNNING)

    try:
        logger.info(f"Match job {job_id} started for opportunity {opportunity_id}")
        start = time.monotonic()

        # Load and normalize data
        raw_opportunities = crm_connector.load()
        opportunities = opp_normaliser.normalise_batch(raw_opportunities)

        # Find the requested opportunity
        opportunity = next((opp for opp in opportunities if opp.id == opportunity_id), None)
        if not opportunity:
            raise ValueError(f"Opportunity {opportunity_id} not found")

        # Load and normalize consultant data
        raw_consultants = engage_connector.load()
        consultants = consultant_normaliser.normalise_batch(raw_consultants)

        # Load and normalize HR data
        raw_hr_records = workday_connector.load()
        hr_records = hr_normaliser.normalise_batch(raw_hr_records)

        # Run matching
        matches = await matcher.match(
            opportunity=opportunity,
            consultants=consultants,
            hr_records=hr_records,
            max_results=max_results,
        )

        elapsed = time.monotonic() - start
        logger.info(
            f"Match job {job_id} complete: {len(matches)} matches in {elapsed:.2f}s"
        )

        await job_store.update_job(
            job_id,
            status=JobStoreStatus.COMPLETE,
            result=matches,
            completed_at=datetime.now(UTC),
        )
    except Exception as e:
        logger.error(
            f"Match job {job_id} failed: {e}",
            exc_info=True,
        )
        await job_store.update_job(
            job_id,
            status=JobStoreStatus.FAILED,
            error=str(e),
            completed_at=datetime.now(UTC),
        )


@router.post("/match/{opportunity_id}/submit", response_model=JobSubmittedResponse, status_code=202)
async def submit_match_job(
    opportunity_id: str,
    background_tasks: BackgroundTasks,
    max_results: int = 10,
    crm_connector: JsonFileConnector = Depends(get_crm_connector),
    engage_connector: JsonFileConnector = Depends(get_engage_connector),
    workday_connector: JsonFileConnector = Depends(get_workday_connector),
    opp_normaliser: OpportunityNormaliser = Depends(get_opportunity_normaliser),
    consultant_normaliser: ConsultantNormaliser = Depends(get_consultant_normaliser),
    hr_normaliser: HrNormaliser = Depends(get_hr_normaliser),
    matcher: ConsultantMatcher = Depends(get_matcher),
) -> JobSubmittedResponse:
    """
    Submit a match job for background processing.

    Returns immediately with a job_id. Use GET /match/jobs/{job_id} to poll for results.

    Args:
        opportunity_id: ID of the opportunity to match
        background_tasks: FastAPI background tasks
        max_results: Maximum number of results to return (default: 10)
        crm_connector: CRM data connector
        engage_connector: Engage data connector
        workday_connector: Workday data connector
        opp_normaliser: Opportunity normaliser
        consultant_normaliser: Consultant normaliser
        hr_normaliser: HR normaliser
        matcher: Consultant matcher

    Returns:
        JobSubmittedResponse with job_id and poll_url
    """
    logger.info(f"Submitting match job for opportunity {opportunity_id}")

    # Create job
    job = await job_store.create_job(opportunity_id)

    # Schedule background task
    background_tasks.add_task(
        run_match_job,
        job.job_id,
        opportunity_id,
        max_results,
        crm_connector,
        engage_connector,
        workday_connector,
        opp_normaliser,
        consultant_normaliser,
        hr_normaliser,
        matcher,
    )

    return JobSubmittedResponse(
        job_id=job.job_id,
        status=JobStatus(job.status.value),
        poll_url=f"/api/v1/match/jobs/{job.job_id}",
    )


@router.get("/match/jobs/{job_id}", response_model=JobStatusResponse)
async def get_match_job(job_id: str) -> JobStatusResponse:
    """
    Poll job status and results.

    When status == 'complete', results are included.
    Frontend should poll every 2 seconds until status is complete or failed.

    Args:
        job_id: Job ID to query

    Returns:
        JobStatusResponse with current status and results (if complete)

    Raises:
        HTTPException: If job not found
    """
    job = await job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    return JobStatusResponse(
        job_id=job.job_id,
        opportunity_id=job.opportunity_id,
        status=JobStatus(job.status.value),
        created_at=job.created_at,
        completed_at=job.completed_at,
        results=job.result,
        error=job.error,
    )
