"""
Post Generator - Main AI content generation orchestrator.
Coordinates Claude/OpenAI API calls, prompts, and SEO optimization.
"""

import json
import logging
import re
from typing import Optional, Dict, Any

from app.ai.base_client import AIClient
from app.ai.prompts import (
    build_system_prompt,
    build_post_generation_prompt,
    build_meta_title_prompt,
    build_meta_description_prompt,
    build_keywords_extraction_prompt,
)

logger = logging.getLogger(__name__)


class PostGenerator:
    """
    AI-powered blog post generator.

    Orchestrates the multi-step process of generating a complete blog post:
    1. Generate main content
    2. Generate meta title
    3. Generate meta description
    4. Extract keywords
    """

    def __init__(self, ai_client: AIClient):
        """
        Initialize post generator.

        Args:
            ai_client: AI client instance (Claude or OpenAI)
        """
        self.ai_client = ai_client

    async def generate_post(
        self,
        topic: str,
        keyword: Optional[str] = None,
        length: str = "long",
        language: str = "en",
        tone: str = "professional",
        expertise: str = "general topics",
        additional_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a complete blog post with SEO metadata.

        Args:
            topic: Post topic/title
            keyword: Optional target SEO keyword
            length: Post length (short/medium/long/very_long)
            language: Target language (en, pl, etc.)
            tone: Writing tone (professional, casual, friendly)
            expertise: Domain expertise for AI persona
            additional_context: Optional additional context

        Returns:
            Dictionary with post data:
            {
                "title": str,
                "content": str,
                "meta_title": str,
                "meta_description": str,
                "keywords": list[str],
                "tokens_used": int,
                "word_count": int,
                "ai_model": str,
            }
        """
        try:
            logger.info(f"Generating post: topic='{topic}', keyword='{keyword}', length={length}")

            total_tokens = 0

            # Step 1: Build system prompt
            system_prompt = build_system_prompt(
                expertise=expertise,
                tone=tone,
                language=language,
            )

            # Step 2: Build generation prompt
            generation_prompt = build_post_generation_prompt(
                topic=topic,
                keyword=keyword,
                length=length,
                language=language,
                additional_context=additional_context,
            )

            # Step 3: Generate main content
            logger.info("Generating main content...")
            content_response = await self.ai_client.generate_text(
                prompt=generation_prompt,
                system_prompt=system_prompt,
            )
            content = content_response.content
            total_tokens += content_response.total_tokens

            if not content:
                raise ValueError("Generated content is empty")

            # Extract title from content
            title = self._extract_title(content, topic)

            # Step 4: Generate meta title
            logger.info("Generating meta title...")
            meta_title_prompt = build_meta_title_prompt(content, keyword)
            meta_title_response = await self.ai_client.generate_text(
                prompt=meta_title_prompt,
                max_tokens=100,
            )
            meta_title = meta_title_response.content.strip()[:70]
            total_tokens += meta_title_response.total_tokens

            # Step 5: Generate meta description
            logger.info("Generating meta description...")
            meta_desc_prompt = build_meta_description_prompt(content, keyword)
            meta_desc_response = await self.ai_client.generate_text(
                prompt=meta_desc_prompt,
                max_tokens=200,
            )
            meta_description = meta_desc_response.content.strip()[:160]
            total_tokens += meta_desc_response.total_tokens

            # Step 6: Extract keywords
            logger.info("Extracting keywords...")
            keywords_prompt = build_keywords_extraction_prompt(content)
            keywords_response = await self.ai_client.generate_text(
                prompt=keywords_prompt,
                max_tokens=200,
            )
            total_tokens += keywords_response.total_tokens

            # Parse keywords JSON
            keywords = self._parse_keywords(keywords_response.content)

            # Add main keyword if not already present
            if keyword and keyword.lower() not in [k.lower() for k in keywords]:
                keywords.insert(0, keyword)

            # Calculate word count
            word_count = len(self._strip_html(content).split())

            # Calculate estimated cost
            estimated_cost = self.ai_client.estimate_cost(
                input_tokens=total_tokens // 2,
                output_tokens=total_tokens // 2,
            )

            logger.info(f"Post generated: {word_count} words, {total_tokens} tokens, ${estimated_cost:.4f}")

            return {
                "title": title,
                "content": content,
                "meta_title": meta_title,
                "meta_description": meta_description,
                "keywords": keywords,
                "tokens_used": total_tokens,
                "word_count": word_count,
                "ai_model": self.ai_client.model_name,
                "estimated_cost": estimated_cost,
            }

        except Exception as e:
            logger.error(f"Error generating post: {e}", exc_info=True)
            raise

    def _extract_title(self, content: str, fallback_topic: str) -> str:
        """
        Extract title from HTML or markdown content.

        Args:
            content: HTML or Markdown content
            fallback_topic: Fallback topic to use if no title found

        Returns:
            Extracted title
        """
        # Try HTML h1 first
        h1_match = re.search(r'<h1[^>]*>([^<]+)</h1>', content, re.IGNORECASE)
        if h1_match:
            return h1_match.group(1).strip()

        # Try HTML h2
        h2_match = re.search(r'<h2[^>]*>([^<]+)</h2>', content, re.IGNORECASE)
        if h2_match:
            return h2_match.group(1).strip()

        # Try Markdown headings
        lines = content.strip().split("\n")
        for line in lines:
            line = line.strip()
            if line.startswith("# "):
                return line[2:].strip()
            elif line.startswith("## "):
                return line[3:].strip()

        # Use topic as fallback
        return fallback_topic

    def _parse_keywords(self, keywords_json: str) -> list[str]:
        """
        Parse keywords from JSON string.

        Args:
            keywords_json: JSON string containing keywords array

        Returns:
            List of keywords
        """
        try:
            content = keywords_json.strip()

            # Handle markdown code blocks
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            keywords = json.loads(content.strip())

            if isinstance(keywords, list):
                return [str(k) for k in keywords if k]
            return []

        except json.JSONDecodeError:
            logger.warning("Failed to parse keywords JSON")
            return []

    def _strip_html(self, content: str) -> str:
        """Remove HTML tags from content."""
        return re.sub(r'<[^>]+>', ' ', content)


# Factory function
def get_post_generator(ai_client: AIClient) -> PostGenerator:
    """Get a post generator instance with the given AI client."""
    return PostGenerator(ai_client)
