import pandas as pd

from app import dataframe_to_excel, filter_contexts
from classification import classify_context
from paper_profile import extract_keywords
from reference_library import load_reference_library
import multi_paper_service
from multi_paper_service import compare_reference_lists, extract_dois, load_dois_from_upload


def test_filter_contexts_matches_text_without_case_sensitivity():
    contexts = [
        {"context": "Temperature sensing in living cells", "citing_paper_title": "A"},
        {"context": "Magnetic field measurement", "citing_paper_title": "B"},
    ]

    assert filter_contexts(contexts, "TEMPERATURE") == [contexts[0]]


def test_dataframe_to_excel_preserves_comparison_table_columns_and_values():
    from io import BytesIO

    table = pd.DataFrame([{"Reference": "Shared method", "Used by selected articles": 2}])

    workbook = dataframe_to_excel(table)
    restored = pd.read_excel(BytesIO(workbook))

    assert restored.to_dict("records") == table.to_dict("records")


def test_classify_context_exposes_method_evidence():
    result = classify_context("We used this protocol to measure temperature.")

    assert result["classification"] == "Method"
    assert "protocol" in result["matched_phrases"]


def test_classify_context_marks_unmatched_text_as_unclear():
    result = classify_context("Citation [12].")

    assert result["classification"] == "Unclear"
    assert result["confidence"] == "Low"


def test_extract_keywords_uses_title_and_abstract():
    keywords = extract_keywords("Quantum sensing", "Quantum sensing enables sensitive measurements.")

    assert keywords[0] == "quantum"


def test_load_reference_library_reads_zotero_wrapped_csv():
    export = 'Key,"Title","DOI";;;\nABC,"A useful paper","10.1000/example";;;\n'

    library = load_reference_library(export)

    assert library.at[0, "Title"] == "A useful paper"
    assert library.at[0, "DOI"] == "10.1000/example"


def test_extract_dois_normalises_and_deduplicates_values():
    assert extract_dois(["https://doi.org/10.1000/Example.", "10.1000/example", "no DOI"]) == ["10.1000/example"]


def test_load_dois_from_excel_upload_without_header():
    from io import BytesIO

    output = BytesIO()
    pd.DataFrame([["10.1000/first"], ["10.1000/second"]]).to_excel(output, index=False, header=False)
    assert load_dois_from_upload("articles.xlsx", output.getvalue()) == ["10.1000/first", "10.1000/second"]


def test_fetch_references_treats_null_data_as_an_empty_list(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"data": None}

    monkeypatch.setattr(multi_paper_service.requests, "get", lambda *args, **kwargs: Response())

    assert multi_paper_service._fetch_references("paper-id") == []


def test_compare_reference_lists_counts_shared_reference_and_classifies_context(monkeypatch):
    monkeypatch.setattr(multi_paper_service, "_fetch_paper", lambda doi: {"paperId": doi, "title": f"Source {doi}", "year": 2024})
    monkeypatch.setattr(
        multi_paper_service,
        "_fetch_references",
        lambda paper_id: [{"citedPaper": {"title": "Shared method", "year": 2020, "externalIds": {"DOI": "10.1000/shared"}}, "contexts": ["We used this method."], "intents": []}],
    )

    result = compare_reference_lists(["10.1000/a", "10.1000/b"])

    assert result["references"][0]["source_count"] == 2
    assert result["references"][0]["primary_classification"] == "Method"
