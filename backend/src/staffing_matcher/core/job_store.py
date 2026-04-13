"""In-memory job store for background matching tasks."""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    """Status of a background job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class MatchJob:
    """Background matching job."""

    job_id: str
    opportunity_id: str
    status: JobStatus = JobStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    result: list[Any] | None = None
    error: str | None = None


# NOTE: This is an in-memory store suitable for MVP / single-process deployment.
# For production with multiple uvicorn workers or horizontal scaling,
# replace with a Redis-backed store (e.g. using redis-py with asyncio).

# Module-level store — fine for MVP single-process deployment
_jobs: dict[str, MatchJob] = {}
_lock = asyncio.Lock()


async def create_job(opportunity_id: str) -> MatchJob:
    """
    Create a new match job.

    Args:
        opportunity_id: ID of the opportunity to match

    Returns:
        Created MatchJob instance
    """
    async with _lock:
        job = MatchJob(job_id=str(uuid.uuid4()), opportunity_id=opportunity_id)
        _jobs[job.job_id] = job
        return job


async def get_job(job_id: str) -> MatchJob | None:
    """
    Get a job by ID.

    Args:
        job_id: Job ID to retrieve

    Returns:
        MatchJob if found, None otherwise
    """
    return _jobs.get(job_id)


async def update_job(job_id: str, **kwargs) -> None:
    """
    Update job fields.

    Args:
        job_id: Job ID to update
        **kwargs: Fields to update
    """
    async with _lock:
        if job_id in _jobs:
            for k, v in kwargs.items():
                setattr(_jobs[job_id], k, v)


async def list_jobs() -> list[MatchJob]:
    """
    List all jobs (for debugging/admin).

    Returns:
        List of all jobs
    """
    return list(_jobs.values())


async def clear_jobs() -> None:
    """Clear all jobs (for testing)."""
    async with _lock:
        _jobs.clear()
