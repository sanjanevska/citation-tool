"""Compare reference lists across a small set of papers."""

from __future__ import annotations

import re
from collections import Counter
from io import BytesIO, StringIO
from typing import Any

import pandas as pd
import requests

from citation_service import SEMANTIC_SCHOLAR_URL, normalise_doi
from classification import CATEGORY_ORDER, classify_contexts

DOI_PATTERN = re.compile(r"10\.\d{4,9}/[-._;()/:a-z0-9]+", re.IGNORECASE)


def extract_dois(values: list[object]) -> list[str]:
    """Extract, normalise, and de-duplicate DOI values while preserving order."""
    dois, seen = [], set()
    for value in values:
        if value is None or pd.isna(value):
            continue
        for match in DOI_PATTERN.findall(str(value)):
            doi = normalise_doi(match).rstrip(".,;)").lower()
            if doi not in seen:
                seen.add(doi)
                dois.append(doi)
    return dois


def load_dois_from_upload(name: str, content: bytes) -> list[str]:
    """Read DOI values from an Excel or CSV upload, with or without a header."""
    if name.lower().endswith((".xlsx", ".xls")):
        frame = pd.read_excel(BytesIO(content), header=None)
    else:
        frame = pd.read_csv(StringIO(content.decode("utf-8-sig")), header=None)
    return extract_dois(frame.to_numpy().flatten().tolist())


def _reference_key(paper: dict[str, Any]) -> str | None:
    external_ids = paper.get("externalIds") or {}
    if doi := external_ids.get("DOI"):
        return "doi:" + normalise_doi(str(doi)).lower()
    title = re.sub(r"[^a-z0-9]", "", (paper.get("title") or "").casefold())
    if title and (year := paper.get("year")):
        return f"title-year:{title}:{year}"
    return None


def _fetch_paper(doi: str) -> dict[str, Any]:
    response = requests.get(f"{SEMANTIC_SCHOLAR_URL}/paper/DOI:{doi}", params={"fields": "paperId,title,year,externalIds"}, timeout=20)
    response.raise_for_status()
    return response.json()


def _fetch_references(paper_id: str) -> list[dict[str, Any]]:
    # Smaller pages are more reliable when citation contexts are requested.
    references, offset, limit = [], 0, 100
    fields = "citedPaper.paperId,citedPaper.title,citedPaper.year,citedPaper.externalIds,contexts,intents,isInfluential"
    while True:
        response = requests.get(f"{SEMANTIC_SCHOLAR_URL}/paper/{paper_id}/references", params={"fields": fields, "limit": limit, "offset": offset}, timeout=30)
        response.raise_for_status()
        # Semantic Scholar sometimes returns ``data: null`` for a paper with
        # no indexed references. Treat it as an empty reference list rather
        # than allowing ``list.extend(None)`` to abort the whole comparison.
        page = response.json().get("data") or []
        if not isinstance(page, list):
            raise requests.RequestException("The reference-list response had an unexpected data format.")
        references.extend(page)
        if len(page) < limit:
            return references
        offset += limit


def compare_reference_lists(dois: list[str]) -> dict[str, Any]:
    """Find shared references and classify available contexts in the source papers."""
    dois = extract_dois(dois)
    if not dois:
        raise ValueError("Provide at least one DOI.")
    if len(dois) > 20:
        raise ValueError("This comparison accepts at most 20 DOI values.")
    grouped: dict[str, dict[str, Any]] = {}
    sources, errors = [], []
    for doi in dois:
        try:
            source = _fetch_paper(doi)
            source_label = source.get("title") or doi
            source_references = _fetch_references(source["paperId"])
            sources.append({"doi": doi, "title": source_label, "year": source.get("year")})
            for reference in source_references:
                cited_paper = reference.get("citedPaper") or {}
                if not (key := _reference_key(cited_paper)):
                    continue
                record = grouped.setdefault(key, {"reference_doi": (cited_paper.get("externalIds") or {}).get("DOI", ""), "reference_title": cited_paper.get("title") or "Untitled reference", "reference_year": cited_paper.get("year"), "source_papers": {}, "contexts": []})
                record["source_papers"][doi] = source_label
                for context in reference.get("contexts") or []:
                    record["contexts"].append({"source_doi": doi, "citing_paper_title": source_label, "year": source.get("year"), "context": context, "context_source": "Citation-context snippet returned by Semantic Scholar", "intents": reference.get("intents") or [], "is_influential": reference.get("isInfluential", False)})
        except requests.RequestException as error:
            errors.append(f"{doi}: {error}")
    references = []
    for record in grouped.values():
        contexts = classify_contexts(record.pop("contexts"))
        counts = Counter(item["classification"] for item in contexts)
        primary = max(CATEGORY_ORDER, key=lambda category: (counts[category], -CATEGORY_ORDER.index(category))) if contexts else "No context available"
        references.append({**record, "source_count": len(record["source_papers"]), "source_titles": list(record["source_papers"].values()), "context_count": len(contexts), "primary_classification": primary, "classification_summary": ", ".join(f"{category}: {counts[category]}" for category in CATEGORY_ORDER if counts[category]) or "No citation contexts returned", "contexts": contexts})
    return {"requested_count": len(dois), "sources": sources, "errors": errors, "references": sorted(references, key=lambda item: (-item["source_count"], item["reference_title"].casefold()))}
