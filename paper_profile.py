"""Create a lightweight topical profile from a paper's title and abstract."""

from __future__ import annotations

from collections import Counter
import re


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into",
    "is", "it", "its", "of", "on", "or", "that", "the", "their", "this", "to", "we",
    "with", "will", "our", "these", "using", "used", "use", "can", "may", "have", "has",
    "paper", "study", "results", "show", "shows", "new", "based", "than", "which",
}


def extract_keywords(title: str, abstract: str | None, limit: int = 8) -> list[str]:
    """Return frequent meaningful terms, giving title words an extra signal."""
    title_tokens = re.findall(r"[a-zA-Z][a-zA-Z-]{2,}", title.casefold())
    abstract_tokens = re.findall(r"[a-zA-Z][a-zA-Z-]{2,}", (abstract or "").casefold())
    tokens = [token for token in abstract_tokens if token not in STOP_WORDS]
    # A title is a concise author-provided description, so count it twice.
    tokens.extend(token for token in title_tokens for _ in range(2) if token not in STOP_WORDS)
    return [word for word, _ in Counter(tokens).most_common(limit)]
