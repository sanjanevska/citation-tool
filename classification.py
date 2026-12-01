"""Explainable, keyword-based citation-context classification.

This is deliberately a transparent MVP rather than a claim that a language
model has understood a paper. Each result carries the phrases responsible for
its label so a researcher can verify or override it.
"""

from __future__ import annotations

from collections.abc import Iterable


CATEGORY_ORDER = ("Method", "Theory", "Empirical evidence", "Background", "Unclear")

CATEGORY_RULES = {
    "Method": (
        "method", "methodology", "protocol", "procedure", "algorithm", "framework",
        "approach", "technique", "we use", "we used", "using the", "implemented",
        "measurement", "measured", "experiment",
    ),
    "Theory": (
        "theory", "theoretical", "model", "hypothesis", "mechanism", "explains",
        "predicts", "conceptual", "framework proposes",
    ),
    "Empirical evidence": (
        "demonstrated", "observed", "found that", "showed that", "results", "evidence",
        "data", "measured", "reported", "experimentally",
    ),
    "Background": (
        "previous work", "prior work", "has been", "is known", "widely used",
        "important", "overview", "review", "recently", "application",
    ),
}


def _matched_phrases(text: str, phrases: tuple[str, ...]) -> list[str]:
    """Find phrases without double-counting a short phrase inside a long one."""
    found = [phrase for phrase in phrases if phrase in text]
    selected: list[str] = []
    for phrase in sorted(found, key=len, reverse=True):
        if not any(phrase in longer_phrase for longer_phrase in selected):
            selected.append(phrase)
    return sorted(selected, key=found.index)


def classify_context(context: str) -> dict[str, object]:
    """Assign one category and return evidence that supports the assignment."""
    text = context.casefold()
    matches = {
        category: _matched_phrases(text, phrases)
        for category, phrases in CATEGORY_RULES.items()
    }
    matches = {category: phrases for category, phrases in matches.items() if phrases}

    if not matches:
        return {
            "classification": "Unclear",
            "confidence": "Low",
            "matched_phrases": [],
            "rationale": "No MVP classification keywords matched this citation context.",
        }

    # CATEGORY_ORDER makes ties predictable and favors concrete method usage.
    category = max(
        matches,
        key=lambda name: (len(matches[name]), -CATEGORY_ORDER.index(name)),
    )
    phrases = matches[category]
    confidence = "High" if len(phrases) >= 2 else "Medium"
    return {
        "classification": category,
        "confidence": confidence,
        "matched_phrases": phrases,
        "rationale": f"Matched {', '.join(repr(phrase) for phrase in phrases)} in the citation text.",
    }


def classify_contexts(contexts: Iterable[dict]) -> list[dict]:
    """Return copies of context records augmented with classifier output."""
    classified = []
    for item in contexts:
        classified.append({**item, **classify_context(item["context"])})
    return classified
