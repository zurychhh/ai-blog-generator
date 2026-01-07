"""
SEO Service - SEO optimization utilities.
Readability scoring, keyword analysis, and SEO scoring algorithm.

This is the CRITICAL RTB #2 - the quality gate that determines
whether posts get auto-published or saved as drafts.
"""

import re
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

import textstat
from slugify import slugify as python_slugify

logger = logging.getLogger(__name__)


class SEOService:
    """SEO optimization service."""

    @staticmethod
    def calculate_readability_score(content: str) -> float:
        """
        Calculate Flesch Reading Ease score.

        Score interpretation:
        - 90-100: Very Easy (5th grade)
        - 80-90: Easy (6th grade)
        - 70-80: Fairly Easy (7th grade)
        - 60-70: Standard (8th-9th grade)
        - 50-60: Fairly Difficult (10th-12th grade)
        - 30-50: Difficult (College)
        - 0-30: Very Confusing (College graduate)

        Args:
            content: Text or HTML content

        Returns:
            Readability score (0-100, higher is better)
        """
        try:
            # Remove HTML tags and markdown for accurate measurement
            clean_text = SEOService._strip_html_and_markdown(content)

            if not clean_text or len(clean_text.split()) < 10:
                return 50.0  # Return neutral score for very short content

            # Calculate Flesch Reading Ease
            score = textstat.flesch_reading_ease(clean_text)

            # Ensure score is in valid range
            return max(0.0, min(100.0, score))

        except Exception as e:
            logger.error(f"Error calculating readability: {e}")
            return 50.0  # Return neutral score on error

    @staticmethod
    def calculate_keyword_density(content: str, keywords: List[str]) -> Dict[str, float]:
        """
        Calculate keyword density percentages.

        Optimal density: 1-2% for main keyword, 0.5-1% for related keywords.

        Args:
            content: Text or HTML content
            keywords: List of keywords to analyze

        Returns:
            Dictionary mapping keyword -> density percentage
        """
        try:
            clean_text = SEOService._strip_html_and_markdown(content).lower()
            words = clean_text.split()
            total_words = len(words)

            if total_words == 0:
                return {}

            densities = {}
            for keyword in keywords:
                keyword_lower = keyword.lower()
                # Count occurrences (supports multi-word keywords)
                count = clean_text.count(keyword_lower)
                # Calculate density as percentage
                keyword_word_count = len(keyword_lower.split())
                density = (count * keyword_word_count / total_words) * 100
                densities[keyword] = round(density, 2)

            return densities

        except Exception as e:
            logger.error(f"Error calculating keyword density: {e}")
            return {}

    @staticmethod
    def generate_slug(title: str, max_length: int = 100) -> str:
        """
        Generate URL-friendly slug from title.

        Args:
            title: Post title
            max_length: Maximum slug length

        Returns:
            URL slug
        """
        return python_slugify(title, max_length=max_length)

    @staticmethod
    def generate_excerpt(content: str, max_length: int = 160) -> str:
        """
        Extract excerpt from content.

        Args:
            content: Post content
            max_length: Maximum excerpt length

        Returns:
            Excerpt string
        """
        clean_text = SEOService._strip_html_and_markdown(content)
        sentences = re.split(r'[.!?]+', clean_text)

        excerpt = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            if len(excerpt) + len(sentence) + 2 <= max_length:
                excerpt += sentence + ". "
            else:
                break

        if not excerpt and clean_text:
            # Fallback: truncate to max_length
            excerpt = clean_text[:max_length-3] + "..."

        return excerpt.strip()

    @staticmethod
    def generate_schema_markup(
        post_title: str,
        post_content: str,
        published_url: Optional[str] = None,
        author_name: str = "AI Blog Generator",
        published_at: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Generate Article schema markup (JSON-LD).

        Args:
            post_title: Post title
            post_content: Post content
            published_url: Published URL
            author_name: Author name
            published_at: Publication datetime

        Returns:
            Schema.org Article markup as dict
        """
        schema = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": post_title[:110],  # Max 110 chars for Google
            "author": {
                "@type": "Person",
                "name": author_name
            },
        }

        if published_url:
            schema["url"] = published_url
            schema["mainEntityOfPage"] = {
                "@type": "WebPage",
                "@id": published_url
            }

        if published_at:
            schema["datePublished"] = published_at.isoformat()
            schema["dateModified"] = published_at.isoformat()

        # Extract excerpt for description
        excerpt = SEOService.generate_excerpt(post_content, max_length=200)
        if excerpt:
            schema["description"] = excerpt

        # Word count
        clean_text = SEOService._strip_html_and_markdown(post_content)
        word_count = len(clean_text.split())
        schema["wordCount"] = word_count

        return schema

    @staticmethod
    def generate_og_tags(
        title: str,
        description: str,
        url: Optional[str] = None,
        image_url: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Generate Open Graph meta tags.

        Args:
            title: Page title
            description: Page description
            url: Canonical URL
            image_url: OG image URL

        Returns:
            Dictionary of OG tags
        """
        tags = {
            "og:title": title[:70],
            "og:description": description[:160],
            "og:type": "article",
        }

        if url:
            tags["og:url"] = url

        if image_url:
            tags["og:image"] = image_url

        # Twitter Card tags
        tags["twitter:card"] = "summary_large_image"
        tags["twitter:title"] = title[:70]
        tags["twitter:description"] = description[:160]

        if image_url:
            tags["twitter:image"] = image_url

        return tags

    @staticmethod
    def _strip_html_and_markdown(content: str) -> str:
        """
        Remove HTML tags and markdown formatting from content.

        Args:
            content: HTML or Markdown content

        Returns:
            Plain text
        """
        # Remove HTML tags
        content = re.sub(r'<[^>]+>', ' ', content)

        # Remove code blocks
        content = re.sub(r'```[\s\S]*?```', '', content)

        # Remove inline code
        content = re.sub(r'`[^`]+`', '', content)

        # Remove links (keep text)
        content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)

        # Remove images
        content = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', '', content)

        # Remove bold/italic markers
        content = re.sub(r'[\*_]{1,2}([^\*_]+)[\*_]{1,2}', r'\1', content)

        # Remove headings markers
        content = re.sub(r'^#+\s+', '', content, flags=re.MULTILINE)

        # Remove list markers
        content = re.sub(r'^\s*[\-\*\+]\s+', '', content, flags=re.MULTILINE)
        content = re.sub(r'^\s*\d+\.\s+', '', content, flags=re.MULTILINE)

        # Remove horizontal rules
        content = re.sub(r'^[\-\*_]{3,}$', '', content, flags=re.MULTILINE)

        # Remove blockquotes
        content = re.sub(r'^>\s+', '', content, flags=re.MULTILINE)

        # Clean up whitespace
        content = re.sub(r'\s+', ' ', content)
        content = re.sub(r'\n{3,}', '\n\n', content)

        return content.strip()


def calculate_seo_score(
    content: str,
    title: str,
    meta_description: str,
    keyword: str,
    readability: Optional[float] = None,
    keyword_density: Optional[Dict[str, float]] = None,
) -> int:
    """
    Calculate overall SEO score (0-100).

    THIS IS THE CRITICAL QUALITY GATE for auto-publishing!

    Scoring breakdown:
    - Title optimization: 20 points
    - Meta description: 15 points
    - Content length: 15 points
    - Keyword usage: 20 points
    - Readability: 15 points
    - Structure: 15 points

    Args:
        content: HTML or text content
        title: Post title
        meta_description: Meta description
        keyword: Main target keyword
        readability: Pre-calculated readability score (optional)
        keyword_density: Pre-calculated keyword density (optional)

    Returns:
        SEO score (0-100)
    """
    score = 0
    keyword_lower = keyword.lower() if keyword else ""

    seo_service = SEOService()

    # Calculate readability if not provided
    if readability is None:
        readability = seo_service.calculate_readability_score(content)

    # Calculate keyword density if not provided
    if keyword_density is None and keyword:
        keyword_density = seo_service.calculate_keyword_density(content, [keyword])

    # Clean content for analysis
    clean_content = seo_service._strip_html_and_markdown(content)

    # === Title optimization (20 points) ===
    title_lower = title.lower() if title else ""
    if keyword_lower and keyword_lower in title_lower:
        score += 10  # Keyword in title
    if 40 <= len(title or "") <= 70:
        score += 5  # Good length (40-70 chars)
    if keyword_lower and title_lower.startswith(keyword_lower[:min(10, len(keyword_lower))]):
        score += 5  # Keyword near start

    # === Meta description (15 points) ===
    meta_lower = (meta_description or "").lower()
    if keyword_lower and keyword_lower in meta_lower:
        score += 8  # Keyword in meta
    if 120 <= len(meta_description or "") <= 160:
        score += 7  # Good length (120-160 chars)

    # === Content length (15 points) ===
    word_count = len(clean_content.split())
    if word_count >= 2000:
        score += 15  # Excellent length
    elif word_count >= 1500:
        score += 12  # Good length
    elif word_count >= 1000:
        score += 8   # Acceptable length
    elif word_count >= 500:
        score += 5   # Short but valid

    # === Keyword usage (20 points) ===
    if keyword_density and keyword:
        main_density = keyword_density.get(keyword, 0)
        if 1.0 <= main_density <= 2.5:
            score += 15  # Optimal density (1-2.5%)
        elif 0.5 <= main_density <= 3.0:
            score += 10  # Acceptable (0.5-3%)
        elif main_density > 0:
            score += 5   # At least present

    # Keyword in first 100 words
    first_100_words = " ".join(clean_content.split()[:100]).lower()
    if keyword_lower and keyword_lower in first_100_words:
        score += 5

    # === Readability (15 points) ===
    if 50 <= readability <= 70:
        score += 15  # Optimal for general audience
    elif 40 <= readability <= 80:
        score += 10  # Acceptable range
    elif readability > 30:
        score += 5   # At least readable

    # === Structure (15 points) ===
    # Check for proper heading structure
    if "<h2" in content.lower() or "## " in content:
        score += 5  # Has H2 headings
    if "<h3" in content.lower() or "### " in content:
        score += 3  # Has H3 subheadings
    if "<ul" in content.lower() or "<ol" in content.lower():
        score += 4  # Has lists
    # Multiple sections
    h2_count = len(re.findall(r'<h2|^##\s', content, re.IGNORECASE | re.MULTILINE))
    if h2_count >= 3:
        score += 3  # Multiple sections (3+)

    # Ensure score doesn't exceed 100
    return min(score, 100)


# Global instance for convenience
_seo_service: Optional[SEOService] = None


def get_seo_service() -> SEOService:
    """Get global SEO service instance."""
    global _seo_service
    if _seo_service is None:
        _seo_service = SEOService()
    return _seo_service
