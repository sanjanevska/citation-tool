"""Data access and shaping functions for the citation-context demo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests


SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1"
DEMO_DATA_PATH = Path(__file__).parent / "data" / "demo_contexts.json"


def load_demo_contexts() -> list[dict[str, Any]]:
    """Return the small, version-controlled data set used for presentations."""
    with DEMO_DATA_PATH.open(encoding="utf-8") as source:
        return json.load(source)


def normalise_doi(value: str) -> str:
    """Accept either a DOI or a common DOI URL and return its bare DOI."""
    return value.strip().removeprefix("https://doi.org/").removeprefix("doi:")


def get_citation_contexts(doi: str, limit: int = 25) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Fetch a paper and citation contexts from Semantic Scholar.

    Semantic Scholar may omit contexts for some citations.  The caller should
    therefore treat an empty result as "no contexts returned", not proof that
    nobody cited the work.
    """
    doi = normalise_doi(doi)
    paper_response = requests.get(
        f"{SEMANTIC_SCHOLAR_URL}/paper/DOI:{doi}",
        params={"fields": "paperId,title,year,abstract,fieldsOfStudy,citationCount"},
        timeout=20,
    )
    paper_response.raise_for_status()
    paper = paper_response.json()

    citation_response = requests.get(
        f"{SEMANTIC_SCHOLAR_URL}/paper/{paper['paperId']}/citations",
        params={
            "fields": "citingPaper.paperId,citingPaper.title,citingPaper.year,contexts,intents,isInfluential",
            "limit": limit,
        },
        timeout=20,
    )
    citation_response.raise_for_status()

    occurrences: list[dict[str, Any]] = []
    for citation in citation_response.json().get("data", []):
        citing_paper = citation.get("citingPaper", {})
        for context in citation.get("contexts") or []:
            occurrences.append(
                {
                    "citing_paper_title": citing_paper.get("title") or "Untitled paper",
                    "year": citing_paper.get("year"),
                    "context": context,
                    "context_source": "Citation-context snippet returned by Semantic Scholar",
                    "intents": citation.get("intents") or [],
                    "is_influential": citation.get("isInfluential", False),
                }
            )

    return paper, occurrences
