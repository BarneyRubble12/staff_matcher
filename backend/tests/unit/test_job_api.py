"""Unit tests for async job API endpoints."""

from __future__ import annotations

import pytest

from staffing_matcher.core import job_store
from staffing_matcher.core.job_store import JobStatus


class TestJobStore:
    """Test the in-memory job store."""

    async def test_create_job(self):
        """Test creating a new job."""
        await job_store.clear_jobs()
        
        job = await job_store.create_job("opp-123")
        
        assert job.job_id is not None
        assert job.opportunity_id == "opp-123"
        assert job.status == JobStatus.PENDING
        assert job.result is None
        assert job.error is None

    async def test_get_job(self):
        """Test retrieving a job by ID."""
        await job_store.clear_jobs()
        
        created_job = await job_store.create_job("opp-456")
        retrieved_job = await job_store.get_job(created_job.job_id)
        
        assert retrieved_job is not None
        assert retrieved_job.job_id == created_job.job_id
        assert retrieved_job.opportunity_id == "opp-456"

    async def test_get_nonexistent_job(self):
        """Test retrieving a job that doesn't exist."""
        await job_store.clear_jobs()
        
        job = await job_store.get_job("nonexistent-id")
        
        assert job is None

    async def test_update_job_status(self):
        """Test updating job status."""
        await job_store.clear_jobs()
        
        job = await job_store.create_job("opp-789")
        assert job.status == JobStatus.PENDING
        
        await job_store.update_job(job.job_id, status=JobStatus.RUNNING)
        
        updated_job = await job_store.get_job(job.job_id)
        assert updated_job.status == JobStatus.RUNNING

    async def test_update_job_result(self):
        """Test updating job with results."""
        await job_store.clear_jobs()
        
        job = await job_store.create_job("opp-101")
        
        test_results = [{"consultant_id": "c1", "score": 0.8}]
        await job_store.update_job(
            job.job_id,
            status=JobStatus.COMPLETE,
            result=test_results,
        )
        
        updated_job = await job_store.get_job(job.job_id)
        assert updated_job.status == JobStatus.COMPLETE
        assert updated_job.result == test_results

    async def test_update_job_error(self):
        """Test updating job with error."""
        await job_store.clear_jobs()
        
        job = await job_store.create_job("opp-202")
        
        await job_store.update_job(
            job.job_id,
            status=JobStatus.FAILED,
            error="Test error message",
        )
        
        updated_job = await job_store.get_job(job.job_id)
        assert updated_job.status == JobStatus.FAILED
        assert updated_job.error == "Test error message"

    async def test_list_jobs(self):
        """Test listing all jobs."""
        await job_store.clear_jobs()
        
        await job_store.create_job("opp-1")
        await job_store.create_job("opp-2")
        await job_store.create_job("opp-3")
        
        jobs = await job_store.list_jobs()
        
        assert len(jobs) == 3
        assert all(job.opportunity_id.startswith("opp-") for job in jobs)

    async def test_concurrent_updates(self):
        """Test that concurrent updates are thread-safe."""
        import asyncio
        
        await job_store.clear_jobs()
        
        job = await job_store.create_job("opp-concurrent")
        
        # Simulate concurrent updates
        async def update_status(status):
            await job_store.update_job(job.job_id, status=status)
        
        await asyncio.gather(
            update_status(JobStatus.RUNNING),
            update_status(JobStatus.RUNNING),
            update_status(JobStatus.RUNNING),
        )
        
        # Job should be in RUNNING state
        updated_job = await job_store.get_job(job.job_id)
        assert updated_job.status == JobStatus.RUNNING


class TestJobLifecycle:
    """Test the complete job lifecycle."""

    async def test_job_lifecycle_success(self):
        """Test successful job lifecycle: pending → running → complete."""
        await job_store.clear_jobs()
        
        # Create job
        job = await job_store.create_job("opp-lifecycle")
        assert job.status == JobStatus.PENDING
        
        # Start running
        await job_store.update_job(job.job_id, status=JobStatus.RUNNING)
        job = await job_store.get_job(job.job_id)
        assert job.status == JobStatus.RUNNING
        
        # Complete with results
        results = [{"consultant_id": "c1", "score": 0.9}]
        await job_store.update_job(
            job.job_id,
            status=JobStatus.COMPLETE,
            result=results,
        )
        job = await job_store.get_job(job.job_id)
        assert job.status == JobStatus.COMPLETE
        assert job.result == results
        assert job.error is None

    async def test_job_lifecycle_failure(self):
        """Test failed job lifecycle: pending → running → failed."""
        await job_store.clear_jobs()
        
        # Create job
        job = await job_store.create_job("opp-fail")
        assert job.status == JobStatus.PENDING
        
        # Start running
        await job_store.update_job(job.job_id, status=JobStatus.RUNNING)
        
        # Fail with error
        await job_store.update_job(
            job.job_id,
            status=JobStatus.FAILED,
            error="Opportunity not found",
        )
        job = await job_store.get_job(job.job_id)
        assert job.status == JobStatus.FAILED
        assert job.error == "Opportunity not found"
        assert job.result is None
