"""
OpenAI API Client - OpenAI GPT implementation.
Alternative AI provider for the blog generator.
"""

import json
import logging
from typing import Optional, List, Dict, Any, Tuple
from openai import AsyncOpenAI

from app.ai.base_client import AIClient, AIResponse

logger = logging.getLogger(__name__)


# OpenAI pricing per 1M tokens (as of 2025)
OPENAI_PRICING = {
    "gpt-4o": {"input": 2.50, "output": 10.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "gpt-4": {"input": 30.0, "output": 60.0},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    "o1": {"input": 15.0, "output": 60.0},
    "o1-mini": {"input": 3.0, "output": 12.0},
}


class OpenAIClient(AIClient):
    """
    Async client for OpenAI API.

    Implements the AIClient interface for OpenAI's GPT models.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        max_tokens: int = 4000,
        temperature: float = 0.7,
    ):
        """
        Initialize OpenAI client.

        Args:
            api_key: OpenAI API key
            model: Model to use (default: gpt-4o)
            max_tokens: Default max tokens for generation
            temperature: Default temperature for sampling
        """
        self.client = AsyncOpenAI(api_key=api_key)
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
        Generate text using OpenAI API.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            max_tokens: Max tokens to generate
            temperature: Temperature for sampling

        Returns:
            AIResponse with generated text and usage info
        """
        try:
            messages = []

            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})

            messages.append({"role": "user", "content": prompt})

            logger.info(f"OpenAI API call: model={self.model}, max_tokens={max_tokens or self.max_tokens}")

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens or self.max_tokens,
                temperature=temperature if temperature is not None else self.temperature,
            )

            content = response.choices[0].message.content or ""

            result = AIResponse(
                content=content,
                input_tokens=response.usage.prompt_tokens if response.usage else 0,
                output_tokens=response.usage.completion_tokens if response.usage else 0,
                total_tokens=response.usage.total_tokens if response.usage else 0,
                model=self.model,
            )

            logger.info(f"OpenAI API success: {result.total_tokens} tokens used")

            return result

        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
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

        Uses OpenAI's JSON mode for reliable JSON output.

        Args:
            prompt: User prompt
            schema: JSON schema for expected output
            system_prompt: Optional system prompt
            max_tokens: Max tokens to generate

        Returns:
            Tuple of (parsed_data, tokens_used)
        """
        # Build prompt with schema
        json_prompt = f"""{prompt}

Respond with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

IMPORTANT: Respond with ONLY valid JSON, no additional text or markdown."""

        system = system_prompt or "You are a helpful assistant that outputs valid JSON. Always respond with properly formatted JSON."

        try:
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": json_prompt},
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens or self.max_tokens,
                temperature=0.3,  # Lower temperature for structured output
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content or "{}"
            tokens_used = response.usage.total_tokens if response.usage else 0

            try:
                data = json.loads(content)
                return data, tokens_used
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON from OpenAI response: {e}")
                return {}, tokens_used

        except Exception as e:
            logger.error(f"OpenAI structured generation error: {e}", exc_info=True)
            raise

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
            formatted_messages = []

            if system_prompt:
                formatted_messages.append({"role": "system", "content": system_prompt})

            for msg in messages:
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

            logger.info(f"OpenAI API with context: {len(messages)} messages")

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                max_tokens=max_tokens or self.max_tokens,
                temperature=temperature if temperature is not None else self.temperature,
            )

            content = response.choices[0].message.content or ""

            result = AIResponse(
                content=content,
                input_tokens=response.usage.prompt_tokens if response.usage else 0,
                output_tokens=response.usage.completion_tokens if response.usage else 0,
                total_tokens=response.usage.total_tokens if response.usage else 0,
                model=self.model,
            )

            logger.info(f"OpenAI API success: {result.total_tokens} tokens used")

            return result

        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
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
        pricing = OPENAI_PRICING.get(
            self.model,
            {"input": 2.50, "output": 10.0}  # Default to gpt-4o pricing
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
        return "openai"
