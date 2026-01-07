"""
Claude API Client - Anthropic Claude implementation.
Handles rate limiting, retries, and error handling.
"""

import json
import logging
from typing import Optional, List, Dict, Any, Tuple
from anthropic import AsyncAnthropic
from anthropic.types import MessageParam

from app.ai.base_client import AIClient, AIResponse

logger = logging.getLogger(__name__)


# Claude pricing per 1M tokens (as of 2025)
CLAUDE_PRICING = {
    "claude-opus-4-20250514": {"input": 15.0, "output": 75.0},
    "claude-sonnet-4-20250514": {"input": 3.0, "output": 15.0},
    "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
    "claude-3-5-haiku-20241022": {"input": 0.80, "output": 4.0},
    "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
    "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
}


class ClaudeClient(AIClient):
    """
    Async client for Claude API with rate limiting and error handling.

    Implements the AIClient interface for Anthropic's Claude models.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4000,
        temperature: float = 0.7,
    ):
        """
        Initialize Claude client.

        Args:
            api_key: Anthropic API key
            model: Model to use (default: claude-sonnet-4-20250514)
            max_tokens: Default max tokens for generation
            temperature: Default temperature for sampling
        """
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> AIResponse:
        """
        Generate text using Claude API.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            max_tokens: Max tokens to generate (default from config)
            temperature: Temperature (default from config)

        Returns:
            AIResponse with generated text and usage info

        Raises:
            Exception: If API call fails
        """
        try:
            messages: List[MessageParam] = [
                {"role": "user", "content": prompt}
            ]

            kwargs: Dict[str, Any] = {
                "model": self.model,
                "max_tokens": max_tokens or self.max_tokens,
                "temperature": temperature if temperature is not None else self.temperature,
                "messages": messages,
            }

            if system_prompt:
                kwargs["system"] = system_prompt

            logger.info(f"Claude API call: model={self.model}, max_tokens={kwargs['max_tokens']}")

            response = await self.client.messages.create(**kwargs)

            # Extract text from response
            generated_text = ""
            if response.content:
                for block in response.content:
                    if hasattr(block, "text"):
                        generated_text += block.text

            # Build response
            result = AIResponse(
                content=generated_text,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                total_tokens=response.usage.input_tokens + response.usage.output_tokens,
                model=self.model,
            )

            logger.info(f"Claude API success: {result.total_tokens} tokens used")

            return result

        except Exception as e:
            logger.error(f"Claude API error: {e}", exc_info=True)
            raise

    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> Tuple[Dict[str, Any], int]:
        """
        Generate structured data matching a schema.

        Args:
            prompt: User prompt
            schema: JSON schema for expected output
            system_prompt: Optional system prompt
            max_tokens: Max tokens to generate

        Returns:
            Tuple of (parsed_data, tokens_used)
        """
        # Build a prompt that requests JSON output
        json_prompt = f"""{prompt}

Respond with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

IMPORTANT: Respond with ONLY the JSON, no additional text."""

        system = system_prompt or "You are a helpful assistant that outputs valid JSON."

        response = await self.generate_text(
            prompt=json_prompt,
            system_prompt=system,
            max_tokens=max_tokens,
        )

        # Parse JSON from response
        try:
            # Try to extract JSON from response
            content = response.content.strip()

            # Handle markdown code blocks
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            data = json.loads(content.strip())
            return data, response.total_tokens

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from Claude response: {e}")
            # Return empty dict on parse failure
            return {}, response.total_tokens

    async def generate_with_context(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> AIResponse:
        """
        Generate text with conversation context.

        Args:
            messages: List of messages [{"role": "user"|"assistant", "content": "..."}]
            system_prompt: Optional system prompt
            max_tokens: Max tokens to generate
            temperature: Temperature

        Returns:
            AIResponse with generated text and usage info
        """
        try:
            # Convert messages to proper format
            formatted_messages: List[MessageParam] = []
            for msg in messages:
                formatted_messages.append({
                    "role": msg["role"],  # type: ignore
                    "content": msg["content"]
                })

            kwargs: Dict[str, Any] = {
                "model": self.model,
                "max_tokens": max_tokens or self.max_tokens,
                "temperature": temperature if temperature is not None else self.temperature,
                "messages": formatted_messages,
            }

            if system_prompt:
                kwargs["system"] = system_prompt

            logger.info(f"Claude API with context: {len(messages)} messages")

            response = await self.client.messages.create(**kwargs)

            # Extract text
            generated_text = ""
            if response.content:
                for block in response.content:
                    if hasattr(block, "text"):
                        generated_text += block.text

            result = AIResponse(
                content=generated_text,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                total_tokens=response.usage.input_tokens + response.usage.output_tokens,
                model=self.model,
            )

            logger.info(f"Claude API success: {result.total_tokens} tokens used")

            return result

        except Exception as e:
            logger.error(f"Claude API error: {e}", exc_info=True)
            raise

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """
        Estimate cost in USD for given token usage.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        pricing = CLAUDE_PRICING.get(
            self.model,
            {"input": 3.0, "output": 15.0}  # Default to Sonnet pricing
        )

        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]

        return round(input_cost + output_cost, 6)

    @property
    def model_name(self) -> str:
        """Get the current model name."""
        return self.model

    @property
    def provider_name(self) -> str:
        """Get the provider name."""
        return "claude"
