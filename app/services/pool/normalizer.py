import re
from typing import Dict, Any

class IdeaNormalizer:
    """Helper to clean, format, and structure generated ideas into a consistent format."""

    @staticmethod
    def normalize_text(text: str) -> str:
        """Strip markdown wrappers, clean whitespace, and normalize capitalization."""
        if not text:
            return ""
        # Clean markdown code blocks
        text = re.sub(r"```[a-zA-Z]*\n", "", text)
        text = text.replace("```", "")
        return text.strip()

    @staticmethod
    def extract_keywords(text: str) -> list[str]:
        """Extract main conceptual keywords for metadata matching."""
        words = re.findall(r"\b[a-zA-Z\-]{4,}\b", text.lower())
        stopwords = {
            "with", "they", "that", "this", "these", "those", "have", "from",
            "your", "their", "about", "would", "could", "should", "there",
            "their", "which", "where", "while", "when", "using", "through",
            "system", "application", "platform", "solution", "project", "design"
        }
        keywords = [w for w in words if w not in stopwords]
        # Return unique keywords, up to 10
        return list(dict.fromkeys(keywords))[:10]
