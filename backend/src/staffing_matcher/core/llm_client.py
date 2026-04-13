"""LLM client interface and Anthropic implementation."""

from __future__ import annotations

from typing import Protocol

from anthropic import AsyncAnthropic
from langsmith import traceable
from pydantic import BaseModel


class LLMClient(Protocol):
    """
    Protocol for LLM client implementations.

    This interface allows swapping LLM providers (Anthropic, OpenAI, etc.)
    without changing agent code.
    """

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """
        Generate text completion from the LLM.

        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text response

        Raises:
            RuntimeError: If LLM API call fails
        """
        ...

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
        temperature: float = 0.7,
    ) -> BaseModel:
        """
        Generate structured output matching a Pydantic model.

        Args:
            prompt: The input prompt
            response_model: Pydantic model class for structured output
            temperature: Sampling temperature

        Returns:
            Instance of response_model with parsed LLM output

        Raises:
            RuntimeError: If LLM API call fails
            ValueError: If LLM output cannot be parsed into response_model
        """
        ...


class AnthropicClient:
    """Anthropic Claude async implementation of LLMClient."""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022") -> None:
        """
        Initialize the async Anthropic client.

        Args:
            api_key: Anthropic API key
            model: Model identifier (default: claude-3-5-sonnet-20241022)
        """
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    @traceable(
        name="llm-generate",
        run_type="llm",
        tags=["llm", "anthropic"],
        metadata={"ls_provider": "anthropic", "ls_model_name": None}  # Will be set dynamically
    )
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """
        Generate text completion from Claude asynchronously.

        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text response

        Raises:
            RuntimeError: If API call fails
        """
        from langsmith import get_current_run_tree
        
        try:
            # Make the async API call to Anthropic
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}],
            )
            
            # Set usage metadata for LangSmith token tracking
            run_tree = get_current_run_tree()
            if run_tree:
                run_tree.extra = run_tree.extra or {}
                run_tree.extra["metadata"] = run_tree.extra.get("metadata", {})
                run_tree.extra["metadata"]["ls_model_name"] = self.model
                
                # Set token usage from Anthropic response
                if hasattr(response, 'usage'):
                    run_tree.outputs = {
                        "usage_metadata": {
                            "input_tokens": response.usage.input_tokens,
                            "output_tokens": response.usage.output_tokens,
                            "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
                        }
                    }
            
            return response.content[0].text
        except Exception as e:
            raise RuntimeError(f"Anthropic API call failed: {e}") from e

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
        temperature: float = 0.7,
    ) -> BaseModel:
        """
        Generate structured output matching a Pydantic model asynchronously.

        Args:
            prompt: The input prompt
            response_model: Pydantic model class for structured output
            temperature: Sampling temperature

        Returns:
            Instance of response_model with parsed LLM output

        Raises:
            RuntimeError: If API call fails
            ValueError: If output cannot be parsed into response_model
        """
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.content[0].text
            return response_model.model_validate_json(text)
        except Exception as e:
            raise ValueError(f"Failed to parse LLM output: {e}") from e
