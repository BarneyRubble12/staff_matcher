"""Unit tests for request logging middleware."""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, Mock, patch
from starlette.requests import Request
from starlette.responses import Response
from starlette.datastructures import Headers

from staffing_matcher.api.middleware import RequestLoggingMiddleware
from staffing_matcher.core.logging import configure_logging, get_logger
from staffing_matcher.core.settings import Settings


@pytest.fixture(autouse=True)
def setup_logging():
    """Configure logging before tests."""
    settings = Settings(env="local")
    configure_logging(settings)


@pytest.fixture
def middleware():
    """Create middleware instance."""
    app = Mock()
    return RequestLoggingMiddleware(app)


@pytest.fixture
def mock_request():
    """Create a mock request."""
    request = Mock(spec=Request)
    request.method = "POST"
    request.url = Mock()
    request.url.path = "/api/v1/match/opp-123"
    return request


@pytest.fixture
def mock_response():
    """Create a mock response."""
    response = Response(content=b"test", status_code=200)
    return response


class TestRequestLoggingMiddleware:
    """Tests for RequestLoggingMiddleware."""

    @pytest.mark.asyncio
    async def test_middleware_adds_request_id_header(self, middleware, mock_request, mock_response):
        """Test that X-Request-ID header is present in all responses."""
        async def call_next(request):
            return mock_response

        response = await middleware.dispatch(mock_request, call_next)

        # Verify X-Request-ID header is present
        assert "X-Request-ID" in response.headers
        assert response.headers["X-Request-ID"] is not None
        assert len(response.headers["X-Request-ID"]) > 0

    @pytest.mark.asyncio
    async def test_middleware_generates_unique_request_ids(self, middleware, mock_request, mock_response):
        """Test that a new UUID is generated per request (two requests → two different IDs)."""
        async def call_next(request):
            return Response(content=b"test", status_code=200)

        # Make first request
        response1 = await middleware.dispatch(mock_request, call_next)
        request_id_1 = response1.headers["X-Request-ID"]

        # Make second request
        response2 = await middleware.dispatch(mock_request, call_next)
        request_id_2 = response2.headers["X-Request-ID"]

        # Verify IDs are different
        assert request_id_1 != request_id_2

    @pytest.mark.asyncio
    async def test_middleware_logs_duration(self, middleware, mock_request, mock_response):
        """Test that duration_ms is a positive number in the log output."""
        with patch("staffing_matcher.api.middleware.log") as mock_log:
            async def call_next(request):
                # Simulate some processing time
                import asyncio
                await asyncio.sleep(0.01)
                return mock_response

            await middleware.dispatch(mock_request, call_next)

            # Verify info was called
            assert mock_log.info.called
            
            # Get the call arguments
            call_args = mock_log.info.call_args
            
            # Verify duration_ms is present and positive
            assert "duration_ms" in call_args[1]
            duration_ms = call_args[1]["duration_ms"]
            assert isinstance(duration_ms, (int, float))
            assert duration_ms > 0

    @pytest.mark.asyncio
    async def test_middleware_logs_request_details(self, middleware, mock_request, mock_response):
        """Test that middleware logs method, path, status_code."""
        with patch("staffing_matcher.api.middleware.log") as mock_log:
            async def call_next(request):
                return mock_response

            await middleware.dispatch(mock_request, call_next)

            # Verify log was called with correct fields
            call_args = mock_log.info.call_args
            assert call_args[0][0] == "request_completed"
            assert call_args[1]["method"] == "POST"
            assert call_args[1]["path"] == "/api/v1/match/opp-123"
            assert call_args[1]["status_code"] == 200
            assert "request_id" in call_args[1]

    @pytest.mark.asyncio
    async def test_middleware_handles_different_status_codes(self, middleware, mock_request):
        """Test that middleware correctly logs different status codes."""
        with patch("staffing_matcher.api.middleware.log") as mock_log:
            async def call_next_404(request):
                return Response(content=b"Not Found", status_code=404)

            await middleware.dispatch(mock_request, call_next_404)

            call_args = mock_log.info.call_args
            assert call_args[1]["status_code"] == 404
