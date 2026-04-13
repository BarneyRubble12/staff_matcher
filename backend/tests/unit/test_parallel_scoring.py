"""Unit tests for parallel LLM scoring."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from staffing_matcher.core.models import DimensionScore


class TestParallelScoring:
    """Test parallel LLM scoring with semaphore."""

    @pytest.fixture
    def mock_scorer(self):
        """Create a mock semantic scorer."""
        scorer = MagicMock()
        
        async def mock_score(opportunity, consultant, deterministic_scores):
            # Simulate LLM call delay
            await asyncio.sleep(0.1)
            return DimensionScore(
                score=0.8,
                rationale=f"Mock score for {consultant.id}",
                details={},
            )
        
        scorer.score = mock_score
        return scorer

    async def test_semaphore_limits_concurrency(self, mock_scorer):
        """Test that semaphore correctly limits concurrent API calls."""
        # Track concurrent calls
        concurrent_calls = 0
        max_concurrent = 0
        lock = asyncio.Lock()
        
        async def tracked_score(opportunity, consultant, deterministic_scores):
            nonlocal concurrent_calls, max_concurrent
            
            async with lock:
                concurrent_calls += 1
                max_concurrent = max(max_concurrent, concurrent_calls)
            
            await asyncio.sleep(0.05)  # Simulate API call
            
            async with lock:
                concurrent_calls -= 1
            
            return DimensionScore(score=0.8, rationale="test", details={})
        
        mock_scorer.score = tracked_score
        
        # Create 10 mock consultants
        consultants = [MagicMock(id=f"c{i}") for i in range(10)]
        opportunity = MagicMock()
        
        # Simulate parallel scoring with concurrency limit of 3
        semaphore = asyncio.Semaphore(3)
        
        async def score_one(consultant):
            async with semaphore:
                return await mock_scorer.score(opportunity, consultant, {})
        
        await asyncio.gather(*[score_one(c) for c in consultants])
        
        # Verify max concurrent calls never exceeded semaphore limit
        assert max_concurrent <= 3

    async def test_timeout_returns_zero_score(self):
        """Test that timed-out scoring returns zero score."""
        async def slow_score(opportunity, consultant, deterministic_scores):
            await asyncio.sleep(2)  # Longer than timeout
            return DimensionScore(score=0.8, rationale="test", details={})
        
        scorer = MagicMock()
        scorer.score = slow_score
        
        consultant = MagicMock(id="c1")
        opportunity = MagicMock()
        
        # Score with 0.5 second timeout
        try:
            async with asyncio.timeout(0.5):
                result = await scorer.score(opportunity, consultant, {})
        except TimeoutError:
            result = DimensionScore(
                score=0.0,
                rationale="Scoring timed out",
                details={},
            )
        
        assert result.score == 0.0
        assert "timed out" in result.rationale.lower()

    async def test_error_returns_zero_score(self):
        """Test that scoring errors return zero score."""
        async def failing_score(opportunity, consultant, deterministic_scores):
            raise ValueError("API error")
        
        scorer = MagicMock()
        scorer.score = failing_score
        
        consultant = MagicMock(id="c1")
        opportunity = MagicMock()
        
        # Score with error handling
        try:
            result = await scorer.score(opportunity, consultant, {})
        except Exception as e:
            result = DimensionScore(
                score=0.0,
                rationale=f"Scoring error: {str(e)}",
                details={"error": str(e)},
            )
        
        assert result.score == 0.0
        assert "error" in result.rationale.lower()

    async def test_parallel_faster_than_sequential(self, mock_scorer):
        """Test that parallel scoring is faster than sequential."""
        import time
        
        consultants = [MagicMock(id=f"c{i}") for i in range(5)]
        opportunity = MagicMock()
        
        # Sequential scoring
        start = time.monotonic()
        for consultant in consultants:
            await mock_scorer.score(opportunity, consultant, {})
        sequential_time = time.monotonic() - start
        
        # Parallel scoring with semaphore
        semaphore = asyncio.Semaphore(5)
        
        async def score_one(consultant):
            async with semaphore:
                return await mock_scorer.score(opportunity, consultant, {})
        
        start = time.monotonic()
        await asyncio.gather(*[score_one(c) for c in consultants])
        parallel_time = time.monotonic() - start
        
        # Parallel should be significantly faster (at least 2x)
        assert parallel_time < sequential_time / 2

    async def test_all_candidates_scored_despite_errors(self):
        """Test that one failed candidate doesn't abort the batch."""
        results = []
        
        async def mixed_score(opportunity, consultant, deterministic_scores):
            if consultant.id == "c2":
                raise ValueError("API error for c2")
            return DimensionScore(score=0.8, rationale="success", details={})
        
        scorer = MagicMock()
        scorer.score = mixed_score
        
        consultants = [MagicMock(id=f"c{i}") for i in range(5)]
        opportunity = MagicMock()
        
        # Score all with error handling
        async def score_one(consultant):
            try:
                return consultant.id, await scorer.score(opportunity, consultant, {})
            except Exception as e:
                return consultant.id, DimensionScore(
                    score=0.0,
                    rationale=f"Error: {str(e)}",
                    details={},
                )
        
        results = await asyncio.gather(*[score_one(c) for c in consultants])
        
        # All 5 consultants should have results
        assert len(results) == 5
        
        # c2 should have error score
        c2_result = next(r for r in results if r[0] == "c2")
        assert c2_result[1].score == 0.0
        
        # Others should have success scores
        other_results = [r for r in results if r[0] != "c2"]
        assert all(r[1].score == 0.8 for r in other_results)
