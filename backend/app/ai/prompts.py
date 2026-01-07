"""
Prompt templates for AI content generation.
Structured prompts for blog posts, SEO metadata, etc.
"""

from typing import Optional


def build_system_prompt(
    expertise: str = "general topics",
    persona: Optional[str] = None,
    tone: str = "professional",
    language: str = "en"
) -> str:
    """
    Build system prompt for the AI based on configuration.

    Args:
        expertise: Domain expertise (e.g., "technology", "marketing", "legal")
        persona: Optional persona description
        tone: Writing tone (professional, casual, friendly, technical)
        language: Target language (en, pl, de, etc.)

    Returns:
        System prompt string
    """
    language_name = {
        "en": "English",
        "pl": "Polish",
        "de": "German",
        "es": "Spanish",
        "fr": "French",
    }.get(language, "English")

    prompt = f"""You are an expert content writer specializing in: {expertise}"""

    if persona:
        prompt += f"\n\nYour writing persona:\n{persona}"

    prompt += f"""

Writing tone: {tone}
Language: {language_name}

WRITING RULES:

1. **SEO Structure:**
   - Use proper HTML heading hierarchy (<h2>, <h3>)
   - Include the main keyword in the first 100 words
   - Keep paragraphs to 3-4 sentences maximum for readability
   - Use <ul>/<li> lists for better scanning

2. **Content Quality:**
   - Write naturally, avoid keyword stuffing
   - Use synonyms and related terms
   - Include specific examples and data when possible
   - Provide actionable insights

3. **Engagement:**
   - Start with a compelling hook
   - Use rhetorical questions occasionally
   - Add practical tips and takeaways
   - End with a clear summary or call-to-action

4. **Format - IMPORTANT:**
   - Write in clean HTML (NOT Markdown!)
   - Use <strong> for emphasis (not **)
   - Use <em> for italics (not *)
   - Use <h2>/<h3> for headings (not # or ##)
   - Use <p> for paragraphs
   - Do NOT start with <h1> - the title is separate
"""

    return prompt


def build_post_generation_prompt(
    topic: str,
    keyword: Optional[str] = None,
    length: str = "long",
    language: str = "en",
    additional_context: Optional[str] = None,
) -> str:
    """
    Build prompt for blog post generation.

    Args:
        topic: Post topic/title
        keyword: Target SEO keyword
        length: Post length (short/medium/long/very_long)
        language: Target language
        additional_context: Optional additional context

    Returns:
        Generation prompt string
    """
    # Word count targets
    word_counts = {
        "short": "500-700",
        "medium": "1000-1500",
        "long": "2000-3000",
        "very_long": "3000-5000"
    }
    target_words = word_counts.get(length, "1000-1500")

    prompt = f"""Write a professional, SEO-optimized blog post on:

TOPIC: {topic}"""

    if keyword:
        prompt += f"\nMAIN SEO KEYWORD: {keyword}"

    prompt += f"""
TARGET LENGTH: {target_words} words
FORMAT: Clean HTML (NOT Markdown)

"""

    if additional_context:
        prompt += f"""ADDITIONAL CONTEXT:
{additional_context}

"""

    prompt += """REQUIRED STRUCTURE:

1. INTRODUCTION:
   - Hook the reader immediately
   - Introduce the topic and its importance
   - Include the main keyword naturally

2. BODY SECTIONS (3-5 sections with <h2>):
   - Each section focused on one aspect
   - Use <h3> for subsections
   - Include bullet points (<ul><li>) where appropriate
   - Add examples and practical tips

3. CONCLUSION:
   - Summarize key points
   - Provide actionable takeaways
   - End with a thought-provoking statement

IMPORTANT RULES:
- Write in clean HTML, NOT Markdown
- Use <strong> instead of **text**
- Use <h2> instead of ## Heading
- Use <p> for paragraphs
- Do NOT include <h1> - the title is generated separately
- Start with a <p> paragraph or a relevant intro element
- Write high-quality, engaging content
- Use the keyword naturally throughout the text
"""

    return prompt


def build_meta_title_prompt(content: str, keyword: Optional[str] = None) -> str:
    """
    Build prompt for meta title generation.

    Args:
        content: Post content
        keyword: Target keyword

    Returns:
        Prompt for meta title
    """
    keyword_instruction = f"Contains the keyword: {keyword}" if keyword else "Contains the main topic keyword"

    prompt = f"""Based on the following article, generate an SEO-friendly meta title.

**Requirements:**
- Maximum 60 characters
- {keyword_instruction}
- Attention-grabbing
- Clearly communicates the topic
- No clickbait

**Article (first 1000 chars):**
{content[:1000]}...

Respond with ONLY the title, no quotes or additional text."""

    return prompt


def build_meta_description_prompt(content: str, keyword: Optional[str] = None) -> str:
    """
    Build prompt for meta description generation.

    Args:
        content: Post content
        keyword: Target keyword

    Returns:
        Prompt for meta description
    """
    keyword_instruction = f"Contains the keyword: {keyword}" if keyword else "Contains the main topic keyword"

    prompt = f"""Based on the following article, generate an SEO-friendly meta description.

**Requirements:**
- Maximum 160 characters
- {keyword_instruction}
- Encourages clicks
- Clearly communicates the article's value
- Ends with a call-to-action or hook

**Article (first 1000 chars):**
{content[:1000]}...

Respond with ONLY the description, no quotes or additional text."""

    return prompt


def build_keywords_extraction_prompt(content: str) -> str:
    """
    Build prompt for keyword extraction.

    Args:
        content: Post content

    Returns:
        Prompt for keyword extraction
    """
    prompt = f"""Analyze the following article and extract 5-10 most important keywords.

**Requirements:**
- Keywords should be 1-3 words each
- Important for SEO
- Natural to the content
- Sorted by importance

**Article (first 2000 chars):**
{content[:2000]}...

Respond in JSON array format, e.g.: ["keyword1", "keyword2", "keyword3"]
ONLY the JSON array, no additional text."""

    return prompt


def build_topic_suggestion_prompt(
    keywords: list[str],
    language: str = "en",
    exclude_topics: Optional[list[str]] = None,
) -> str:
    """
    Build prompt for topic suggestions.

    Args:
        keywords: Target keywords for the blog
        language: Target language
        exclude_topics: Topics to avoid

    Returns:
        Prompt for topic suggestions
    """
    keywords_str = ", ".join(keywords) if keywords else "general topics"

    prompt = f"""Suggest 5 blog post topics related to: {keywords_str}

Requirements:
- Topics should be specific and actionable
- High search potential
- Suitable for {language} audience
- Not too broad, not too narrow
"""

    if exclude_topics:
        prompt += f"\n\nAvoid these topics (already covered):\n- " + "\n- ".join(exclude_topics[:10])

    prompt += """

Respond in JSON format:
[
  {"title": "Topic Title", "keyword": "main keyword", "angle": "unique angle or hook"},
  ...
]
ONLY JSON, no additional text."""

    return prompt
