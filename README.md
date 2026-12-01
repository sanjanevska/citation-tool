# Citation Context Explorer

A [Streamlit](https://streamlit.io) research tool for investigating **why a paper is cited**. Give it a DOI and it shows the sentences in which other papers cite it, sorts them into categories, and visualises the result. It can also compare the reference lists of several articles to find the sources they share.

> **Built with AI assistance.** I built this to practise designing and directing a small tool with an AI coding assistant. See [How it was built](#how-it-was-built).

## Features

- **Citation contexts for one paper:** looks up a DOI through the [Semantic Scholar API](https://api.semanticscholar.org/) and lists the sentences where it is cited, with a text filter
- **Transparent classification:** each context is labelled *Method*, *Theory*, *Empirical evidence*, *Background* or *Unclear* using keyword rules, and the matched phrases are shown as evidence (no black-box model)
- **Keyword profile** of a paper from its title and abstract
- **Shared references across articles:** upload or paste several DOIs, find the references they have in common and see how each one is used; export the comparison to Excel
- **Reference library picker:** choose a paper from a Zotero CSV export (a small sample is included, or upload your own)
- **Demo mode** with prepared data, useful when the live API is rate-limited

## Run it locally

Developed on Python 3.14; the tests also pass on Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover the classifier, keyword extraction, the Zotero CSV reader, DOI handling and the multi-paper comparison. Network calls are replaced with test doubles, so they run offline.

## Project structure

```
app.py                  Streamlit interface
citation_service.py     Fetches citation contexts for one paper
multi_paper_service.py  Compares reference lists across several papers
classification.py       Rule-based classification of citation contexts
paper_profile.py        Keyword extraction
reference_library.py    Zotero CSV reader
data/                   Sample library, example DOI list, demo contexts
scripts/                Small exploration scripts for the OpenAlex and Semantic Scholar APIs
test_app.py             Unit tests
```

## Data note

`data/sample_library.csv` holds bibliographic metadata only (authors, titles, years, DOIs). To use a full Zotero export locally, upload it in the sidebar, or save it as `data/my_library.csv`, which is git-ignored so it stays private.

Citation contexts come from the data source and are single sentences, not a full reading of the citing paper, so the classification is a rough guide.

## How it was built

Built with AI assistance. _Add 2-3 sentences here in your own words: which AI tool you used, what you specified and decided yourself, and how you checked the result (for example by reading and testing the code, or by choosing a rule-based classifier so the output can be explained)._
