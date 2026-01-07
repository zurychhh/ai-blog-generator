"""
Abstract base class for AI clients.
Defines the interface that all AI providers must implement.
"""

from abc import ABC, abstractmethod
from typing import Tuple, Optional, List, Dict, Any
from dataclasses import dataclass


@dataclass
class AIResponse:
    """Standard response from AI client."""
    content: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    model: str

    @property
    def tokens_used(self) -> int:
        """Alias for total_tokens."""
        return self.total_tokens


class AIClient(ABC):
    """
    Abstract base class for AI clients.

    All AI providers (Claude, OpenAI, etc.) must implement this interface
    to ensure consistent behavior across the application.
    """

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> AIResponse:
        """
        Generate text from a prompt.

        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt to set context
            max_tokens: Maximum tokens to generate (overrides default)
            temperature: Temperature for sampling (overrides default)

        Returns:
            AIResponse with generated content and usage info
        """
        pass

    @abstractmethod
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
            prompt: The user prompt
            schema: JSON schema for the expected output
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate

        Returns:
            Tuple of (parsed_data, tokens_used)
        """
        pass

    @abstractmethod
    async def generate_with_context(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> AIResponse:
        """
        Generate text with conversation context.

        Args:
            messages: List of messages [{"role": "user"|"assistant", "content": "..."}]
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Temperature for sampling

        Returns:
            AIResponse with generated content and usage info
        """
        pass

    @abstractmethod
    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """
        Estimate cost in USD for given token usage.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Get the current model name."""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get the provider name (e.g., 'claude', 'openai')."""
        pass
