"""Unit tests for async LLM client."""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from staffing_matcher.core.llm_client import AnthropicClient


class TestAnthropicClientAsync:
    """Test the async Anthropic client implementation."""

    @pytest.fixture
    def mock_anthropic_response(self):
        """Create a mock Anthropic API response."""
        response = MagicMock()
        response.content = [MagicMock(text="Test response")]
        response.usage = MagicMock(
            input_tokens=100,
            output_tokens=50,
        )
        return response

    async def test_generate_returns_string(self, mock_anthropic_response):
        """Test that generate returns a string response."""
        client = AnthropicClient(api_key="test-key", model="claude-haiku-4-5-20251001")
        
        # Mock the async messages.create method
        client.client.messages.create = AsyncMock(return_value=mock_anthropic_response)
        
        result = await client.generate("test prompt", max_tokens=100)
        
        assert isinstance(result, str)
        assert result == "Test response"
        
        # Verify the API was called with correct parameters
        client.client.messages.create.assert_called_once()
        call_kwargs = client.client.messages.create.call_args.kwargs
        assert call_kwargs["model"] == "claude-haiku-4-5-20251001"
        assert call_kwargs["max_tokens"] == 100
        assert call_kwargs["messages"][0]["content"] == "test prompt"

    async def test_generate_with_custom_temperature(self, mock_anthropic_response):
        """Test that temperature parameter is passed correctly."""
        client = AnthropicClient(api_key="test-key")
        client.client.messages.create = AsyncMock(return_value=mock_anthropic_response)
        
        await client.generate("test prompt", temperature=0.1, max_tokens=200)
        
        call_kwargs = client.client.messages.create.call_args.kwargs
        assert call_kwargs["temperature"] == 0.1
        assert call_kwargs["max_tokens"] == 200

    async def test_generate_raises_on_api_error(self):
        """Test that API errors are properly raised."""
        client = AnthropicClient(api_key="test-key")
        client.client.messages.create = AsyncMock(
            side_effect=Exception("API connection failed")
        )
        
        with pytest.raises(RuntimeError, match="Anthropic API call failed"):
            await client.generate("test prompt")

    async def test_client_uses_async_anthropic(self):
        """Test that the client uses AsyncAnthropic."""
        from anthropic import AsyncAnthropic
        
        client = AnthropicClient(api_key="test-key")
        
        assert isinstance(client.client, AsyncAnthropic)
