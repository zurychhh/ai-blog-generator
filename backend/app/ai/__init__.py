"""
AI module - Abstract AI client interface with Claude and OpenAI implementations.
"""

from typing import Optional
from app.ai.base_client import AIClient
from app.ai.claude_client import ClaudeClient
from app.ai.openai_client import OpenAIClient
from app.config import settings


def get_ai_client(
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None
) -> AIClient:
    """
    Factory function to get an AI client instance.

    Args:
        provider: AI provider ("claude" or "openai"). Defaults to settings.
        api_key: API key override. Defaults to settings.
        model: Model override. Defaults to settings.

    Returns:
        AIClient instance

    Raises:
        ValueError: If provider is unknown or API key is missing
    """
    provider = provider or settings.DEFAULT_AI_PROVIDER

    if provider == "claude":
        key = api_key or settings.ANTHROPIC_API_KEY
        if not key:
            raise ValueError("ANTHROPIC_API_KEY is required for Claude provider")
        return ClaudeClient(
            api_key=key,
            model=model or settings.CLAUDE_MODEL,
            max_tokens=settings.CLAUDE_MAX_TOKENS,
            temperature=settings.CLAUDE_TEMPERATURE,
        )

    elif provider == "openai":
        key = api_key or settings.OPENAI_API_KEY
        if not key:
            raise ValueError("OPENAI_API_KEY is required for OpenAI provider")
        return OpenAIClient(
            api_key=key,
            model=model or settings.OPENAI_MODEL,
            max_tokens=settings.OPENAI_MAX_TOKENS,
            temperature=settings.OPENAI_TEMPERATURE,
        )

    else:
        raise ValueError(f"Unknown AI provider: {provider}. Use 'claude' or 'openai'.")


__all__ = ["AIClient", "ClaudeClient", "OpenAIClient", "get_ai_client"]
