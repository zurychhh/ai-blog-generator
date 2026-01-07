"""Tests for SEO service - Critical RTB #2 (SEO Scoring)."""

import pytest
from app.services.seo_service import (
    SEOService,
    calculate_flesch_kincaid_grade,
    calculate_keyword_density,
    calculate_seo_score,
    analyze_content_structure,
    generate_slug,
)
from tests.conftest import SAMPLE_CONTENT_GOOD, SAMPLE_CONTENT_SHORT, SAMPLE_CONTENT_NO_HEADINGS


class TestFleschKincaidGrade:
    """Test readability scoring."""

    def test_simple_text(self):
        """Simple text should have low grade level."""
        text = "The cat sat on the mat. The dog ran in the park."
        grade = calculate_flesch_kincaid_grade(text)
        assert grade < 6  # Elementary school level

    def test_complex_text(self):
        """Complex text should have higher grade level."""
        text = (
            "The implementation of sophisticated algorithmic methodologies "
            "necessitates comprehensive understanding of computational complexity "
            "and asymptotic analysis of time and space requirements."
        )
        grade = calculate_flesch_kincaid_grade(text)
        assert grade > 10  # High school / college level

    def test_empty_text(self):
        """Empty text should return 0."""
        grade = calculate_flesch_kincaid_grade("")
        assert grade == 0.0

    def test_single_word(self):
        """Single word should handle edge case."""
        grade = calculate_flesch_kincaid_grade("Hello")
        assert isinstance(grade, float)


class TestKeywordDensity:
    """Test keyword density calculation."""

    def test_keyword_present(self):
        """Keyword density should be calculated correctly."""
        text = "AI is great. AI helps developers. We love AI technology."
        density = calculate_keyword_density(text, "AI")
        assert density > 0
        assert density < 100

    def test_keyword_not_present(self):
        """Missing keyword should return 0 density."""
        text = "This is a test about programming."
        density = calculate_keyword_density(text, "nonexistent")
        assert density == 0.0

    def test_empty_text(self):
        """Empty text should return 0."""
        density = calculate_keyword_density("", "test")
        assert density == 0.0

    def test_case_insensitive(self):
        """Keyword search should be case-insensitive."""
        text = "Python is great. PYTHON is popular. python developers love it."
        density = calculate_keyword_density(text, "Python")
        # Should find all 3 occurrences
        assert density > 0


class TestContentStructure:
    """Test content structure analysis."""

    def test_good_structure(self):
        """Well-structured content should have high score."""
        structure = analyze_content_structure(SAMPLE_CONTENT_GOOD)
        assert structure["h2_count"] >= 3
        assert structure["h3_count"] >= 1
        assert structure["paragraph_count"] >= 3
        assert structure["has_lists"] is True

    def test_no_headings(self):
        """Content without headings should reflect that."""
        structure = analyze_content_structure(SAMPLE_CONTENT_NO_HEADINGS)
        assert structure["h2_count"] == 0
        assert structure["h3_count"] == 0
        assert structure["paragraph_count"] >= 1

    def test_short_content(self):
        """Short content should have minimal structure."""
        structure = analyze_content_structure(SAMPLE_CONTENT_SHORT)
        assert structure["paragraph_count"] >= 1
        assert structure["h2_count"] == 0


class TestSEOScore:
    """Test the main SEO scoring algorithm - THE QUALITY GATE."""

    def test_good_seo_score(self):
        """Well-optimized content should score above threshold."""
        score = calculate_seo_score(
            content=SAMPLE_CONTENT_GOOD,
            title="Complete Guide to AI Development Best Practices",
            meta_description="Discover the essential best practices for AI development. This comprehensive guide covers fundamentals, production tips, and more.",
            keyword="AI development",
            readability_score=65.0,  # Good readability
            keyword_density=2.5,  # Healthy density
        )
        # Should pass the default threshold of 30
        assert score >= 30
        # Good content should score reasonably high
        assert score >= 50

    def test_poor_seo_score(self):
        """Poorly optimized content should score low."""
        score = calculate_seo_score(
            content=SAMPLE_CONTENT_SHORT,
            title="X",  # Too short
            meta_description="Short",  # Too short
            keyword="blockchain",  # Not in content
            readability_score=20.0,  # Poor readability
            keyword_density=0.0,  # No keyword
        )
        # Should fail most criteria
        assert score < 30

    def test_score_range(self):
        """Score should always be between 0 and 100."""
        # Test edge case - extremely good content
        score_high = calculate_seo_score(
            content=SAMPLE_CONTENT_GOOD * 3,  # Long content
            title="AI Development Best Practices: Complete Guide 2025",
            meta_description="Master AI development with our comprehensive guide covering best practices, tools, and techniques for building production-ready AI systems.",
            keyword="AI",
            readability_score=70.0,
            keyword_density=2.0,
        )
        assert 0 <= score_high <= 100

        # Test edge case - no content
        score_low = calculate_seo_score(
            content="",
            title="",
            meta_description="",
            keyword="test",
            readability_score=0.0,
            keyword_density=0.0,
        )
        assert 0 <= score_low <= 100

    def test_title_length_scoring(self):
        """Title length should affect score."""
        base_params = {
            "content": SAMPLE_CONTENT_GOOD,
            "meta_description": "A good meta description that is the right length for SEO optimization and search results.",
            "keyword": "AI",
            "readability_score": 60.0,
            "keyword_density": 2.0,
        }

        # Optimal title length (50-60 chars)
        score_optimal = calculate_seo_score(
            title="AI Development Best Practices: Complete Guide",
            **base_params
        )

        # Too short title
        score_short = calculate_seo_score(
            title="AI Tips",
            **base_params
        )

        # Too long title
        score_long = calculate_seo_score(
            title="The Complete and Comprehensive Guide to AI Development Best Practices for Professional Developers in 2025",
            **base_params
        )

        # Optimal should score best
        assert score_optimal >= score_short
        assert score_optimal >= score_long

    def test_meta_description_scoring(self):
        """Meta description should affect score."""
        base_params = {
            "content": SAMPLE_CONTENT_GOOD,
            "title": "AI Development Best Practices Guide",
            "keyword": "AI",
            "readability_score": 60.0,
            "keyword_density": 2.0,
        }

        # Optimal meta description (120-160 chars)
        score_optimal = calculate_seo_score(
            meta_description="Discover essential AI development best practices in this comprehensive guide. Learn techniques for building production-ready AI systems.",
            **base_params
        )

        # Too short meta description
        score_short = calculate_seo_score(
            meta_description="AI tips.",
            **base_params
        )

        assert score_optimal > score_short


class TestSlugGeneration:
    """Test slug generation."""

    def test_basic_slug(self):
        """Basic title should generate clean slug."""
        slug = generate_slug("Hello World")
        assert slug == "hello-world"

    def test_special_characters(self):
        """Special characters should be removed."""
        slug = generate_slug("What's New in AI? (2025 Edition)")
        assert "'" not in slug
        assert "?" not in slug
        assert "(" not in slug
        assert ")" not in slug

    def test_multiple_spaces(self):
        """Multiple spaces should become single hyphen."""
        slug = generate_slug("Hello    World")
        assert "--" not in slug
        assert slug == "hello-world"

    def test_unicode(self):
        """Unicode characters should be handled."""
        slug = generate_slug("Artificial Intelligence & Machine Learning")
        assert "&" not in slug


class TestSEOServiceClass:
    """Test the SEOService class."""

    def test_analyze_post(self):
        """Full post analysis should return all metrics."""
        service = SEOService()
        analysis = service.analyze_post(
            title="AI Development Best Practices",
            content=SAMPLE_CONTENT_GOOD,
            meta_description="Learn AI development best practices in this guide.",
            target_keywords=["AI", "development"],
        )

        assert "seo_score" in analysis
        assert "readability_score" in analysis
        assert "word_count" in analysis
        assert "keyword_density" in analysis
        assert "structure" in analysis
        assert "recommendations" in analysis

        assert isinstance(analysis["seo_score"], int)
        assert isinstance(analysis["readability_score"], float)
        assert isinstance(analysis["word_count"], int)

    def test_recommendations(self):
        """Service should provide actionable recommendations."""
        service = SEOService()

        # Test with poor content
        analysis = service.analyze_post(
            title="X",
            content="Short.",
            meta_description="Y",
            target_keywords=["blockchain"],
        )

        # Should have recommendations for improvement
        assert len(analysis["recommendations"]) > 0

    def test_word_count(self):
        """Word count should be accurate."""
        service = SEOService()
        analysis = service.analyze_post(
            title="Test",
            content="<p>One two three four five.</p>",
            meta_description="Test",
            target_keywords=[],
        )

        assert analysis["word_count"] == 5
