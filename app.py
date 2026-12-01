"""A small Streamlit MVP for exploring where a paper is cited."""

from __future__ import annotations

import csv
from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from classification import CATEGORY_ORDER, classify_contexts
from citation_service import get_citation_contexts, load_demo_contexts
from multi_paper_service import compare_reference_lists, extract_dois, load_dois_from_upload
from paper_profile import extract_keywords
from reference_library import load_reference_library


DEMO_PAPER = {
    "title": "Room-temperature quantum sensing in living cells",
    "year": 2013,
    "doi": "10.1038/nature12373",
    "citationCount": "Prepared demonstration",
    "abstract": (
        "This paper demonstrates room-temperature quantum sensing in living cells "
        "using nitrogen-vacancy centres in diamond."
    ),
}
DEFAULT_LIBRARY_PATH = Path(__file__).parent / "data" / "sample_library.csv"
SUPPLIED_DOIS_PATH = Path(__file__).parent / "data" / "supplied_20_dois.csv"


def inject_styles() -> None:
    """Apply a small, local visual theme without needing external assets."""
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at 8% 6%, #ffe2ef 0, transparent 24rem),
                radial-gradient(circle at 94% 15%, #eee1ff 0, transparent 22rem),
                #fffafd;
            color: #44233a;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #fff0f7 0%, #f5edff 100%);
            border-right: 1px solid #f0c7dc;
        }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 { color: #8b285b; }
        h1 { color: #a42e69 !important; letter-spacing: -0.04em; }
        h2, h3 { color: #72254e !important; }
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.82);
            border: 1px solid #f1c6dd;
            border-radius: 16px;
            padding: 0.8rem 1rem;
            box-shadow: 0 5px 16px rgba(132, 49, 96, 0.08);
        }
        [data-testid="stMetricLabel"] { color: #94446f; }
        [data-testid="stMetricValue"] { color: #78264f; }
        .stButton > button, .stDownloadButton > button {
            background: linear-gradient(135deg, #dd5d98, #a85ddb);
            color: white;
            border: 0;
            border-radius: 999px;
            font-weight: 700;
            box-shadow: 0 5px 12px rgba(172, 68, 126, 0.24);
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            color: white;
            border: 0;
            transform: translateY(-1px);
        }
        [data-testid="stExpander"] {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid #ead0e2;
            border-radius: 12px;
        }
        [data-testid="stAlert"] { border-radius: 14px; }
        .stTextInput input, [data-baseweb="select"] > div {
            border-radius: 12px !important;
            border-color: #df9ec1 !important;
            background-color: #fffafd !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def filter_contexts(contexts: list[dict], query: str) -> list[dict]:
    """Filter context rows by a case-insensitive word or phrase."""
    if not query.strip():
        return contexts
    needle = query.casefold().strip()
    return [item for item in contexts if needle in item["context"].casefold()]


def dataframe_to_excel(frame: pd.DataFrame) -> bytes:
    """Return a DataFrame as an in-memory Excel workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Shared references")
    return output.getvalue()


def render_reference_comparison() -> None:
    st.title("Shared Reference Explorer")
    st.caption("Compare the bibliographies of up to 20 articles and inspect how shared references are used.")
    default_dois = extract_dois(SUPPLIED_DOIS_PATH.read_text(encoding="utf-8").splitlines())
    use_supplied = st.checkbox("Use the supplied 20 articles", value=True)
    upload = st.file_uploader("Or upload an Excel or CSV DOI list", type=["xlsx", "xls", "csv"], key="comparison_upload")
    pasted = st.text_area("Or paste DOI values (one per line)", key="comparison_dois")
    try:
        if upload is not None:
            dois = load_dois_from_upload(upload.name, upload.getvalue())
        elif pasted.strip():
            dois = extract_dois(pasted.splitlines())
        elif use_supplied:
            dois = default_dois
        else:
            dois = []
    except (UnicodeDecodeError, ValueError, OSError) as error:
        st.error(f"The DOI list could not be read: {error}")
        return
    st.caption(f"{len(dois)} DOI values ready for comparison (maximum 20).")
    if st.button("Compare reference lists", type="primary"):
        try:
            with st.spinner("Retrieving reference lists and available citation contexts…"):
                st.session_state.reference_comparison = compare_reference_lists(dois)
        except ValueError as error:
            st.error(str(error))
    result = st.session_state.get("reference_comparison")
    if not result:
        st.info("Choose up to 20 DOI values and click **Compare reference lists** to begin.")
        return
    shared = [item for item in result["references"] if item["source_count"] >= 2]
    left, middle, right = st.columns(3)
    left.metric("Articles retrieved", len(result["sources"]))
    middle.metric("Shared references", len(shared))
    right.metric("Reference matches", len(result["references"]))
    st.caption("A shared reference appears in at least two selected articles. DOI matches take priority; title and year are used only when a DOI is unavailable.")
    if result["errors"]:
        st.warning("Some articles could not be retrieved: " + " | ".join(result["errors"]))
    table = pd.DataFrame([{"Reference": item["reference_title"], "DOI": item["reference_doi"], "Year": item["reference_year"], "Used by selected articles": item["source_count"], "Citation contexts available": item["context_count"], "Most common use": item["primary_classification"], "Use breakdown": item["classification_summary"]} for item in shared])
    st.subheader("References used several times")
    st.dataframe(table, use_container_width=True, hide_index=True)
    csv_download, excel_download = st.columns(2)
    with csv_download:
        st.download_button("Download shared-reference results as CSV", table.to_csv(index=False).encode("utf-8"), "shared_references.csv", "text/csv", disabled=table.empty)
    with excel_download:
        st.download_button("Download shared-reference results as Excel", dataframe_to_excel(table), "shared_references.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", disabled=table.empty)
    st.subheader("Citation contexts and classifications")
    if not shared:
        st.info("No shared references were found among the articles retrieved.")
    for item in shared:
        with st.expander(f"{item['reference_title']} — cited by {item['source_count']} selected articles"):
            st.caption(item["classification_summary"])
            st.write("**Cited by:** " + "; ".join(item["source_titles"]))
            if not item["contexts"]:
                st.info("No citation-context snippets were returned for this reference. Its reuse count is still based on the reference lists.")
            for context in item["contexts"]:
                with st.container(border=True):
                    st.markdown(f"**{context['citing_paper_title']}**")
                    st.write(context["context"])
                    st.badge(f"{context['classification']} · {context['confidence']} confidence")
                    st.caption(context["rationale"])


def main() -> None:
    st.set_page_config(page_title="Citation Context Explorer", page_icon="📚", layout="wide")
    inject_styles()
    with st.sidebar:
        mode = st.radio("Analysis", ["Citation contexts for one paper", "Shared references across articles"])
    if mode == "Shared references across articles":
        render_reference_comparison()
        return
    st.title("📚 Citation Context Explorer ✨")
    st.caption("Follow the citation trail and see how research is being used.")

    with st.sidebar:
        st.header("Your paper ✿")
        uploaded_library = st.file_uploader("Add a Zotero CSV library", type="csv")
        library_text = None
        if uploaded_library is not None:
            library_text = uploaded_library.getvalue().decode("utf-8-sig")
        elif DEFAULT_LIBRARY_PATH.exists():
            library_text = DEFAULT_LIBRARY_PATH.read_text(encoding="utf-8-sig")

        selected_library_doi = ""
        if library_text:
            try:
                library = load_reference_library(library_text)
                st.caption(f"📚 {len(library)} references in your library")
                selected_index = st.selectbox(
                    "Choose a library reference",
                    options=[None, *library.index.tolist()],
                    format_func=lambda index: "Type a DOI manually" if index is None else library.at[index, "display_label"],
                )
                if selected_index is not None:
                    selected_library_doi = library.at[selected_index, "DOI"]
                    if not selected_library_doi:
                        st.warning("This library item has no DOI, so it cannot be looked up yet.")
                    elif st.session_state.get("library_selection") != selected_index:
                        st.session_state.doi_input = selected_library_doi
                        st.session_state.library_selection = selected_index
            except (UnicodeDecodeError, csv.Error, ValueError) as error:
                st.warning(f"This library file could not be read: {error}")

        demo_mode = st.checkbox("Use prepared demo data", value=True)
        doi = st.text_input("Paper DOI", value=DEMO_PAPER["doi"], key="doi_input", disabled=demo_mode)
        if not demo_mode:
            st.caption("Live Semantic Scholar requests can be rate-limited or return no context text.")
        load = st.button("Find my citations ✨", type="primary")

    if load:
        try:
            if demo_mode:
                st.session_state.paper = DEMO_PAPER
                st.session_state.contexts = classify_contexts(load_demo_contexts())
                st.session_state.source = "Prepared demo data"
            else:
                with st.spinner("Fetching data from Semantic Scholar…"):
                    st.session_state.paper, contexts = get_citation_contexts(doi)
                    st.session_state.contexts = classify_contexts(contexts)
                st.session_state.source = "Semantic Scholar"
        except requests.HTTPError as error:
            status = error.response.status_code if error.response is not None else "unknown"
            st.error(f"The data source returned HTTP {status}. Try the prepared demo data or try again later.")
        except requests.RequestException as error:
            st.error(f"Could not contact the data source: {error}")

    if "contexts" not in st.session_state:
        st.info("Click **Load citation contexts** to start. Prepared demo data is selected for a dependable presentation.")
        return

    paper = st.session_state.paper
    contexts = st.session_state.contexts
    st.subheader("🌷 " + paper.get("title", "Selected paper"))
    st.caption(f"{paper.get('year', 'Year unknown')} · {st.session_state.source}")
    with st.expander("What is this cited paper about? ✨", expanded=True):
        keywords = extract_keywords(paper.get("title", ""), paper.get("abstract"))
        st.write("**Title/abstract keywords:** " + (" · ".join(keywords) if keywords else "Not available"))
        if paper.get("fieldsOfStudy"):
            st.write("**Fields of study:** " + " · ".join(paper["fieldsOfStudy"]))
        if paper.get("abstract"):
            st.write(paper["abstract"])
        else:
            st.info("No abstract was returned by the data source, so topic keywords cannot be generated.")

    left, middle, right = st.columns(3)
    left.metric("Citation contexts shown", len(contexts))
    middle.metric("Citing papers", len({item["citing_paper_title"] for item in contexts}))
    right.metric("Reported citations", paper.get("citationCount", "Not available"))

    st.subheader("How is this paper being used by other authors? 💗")
    classification_counts = (
        pd.Series([item["classification"] for item in contexts])
        .value_counts()
        .reindex(CATEGORY_ORDER, fill_value=0)
        .rename_axis("Classification")
        .reset_index(name="Contexts")
    )
    chart = px.pie(
        classification_counts,
        names="Classification",
        values="Contexts",
        color="Classification",
        color_discrete_map={
            "Method": "#d95591",
            "Theory": "#a561d5",
            "Empirical evidence": "#ee9c6b",
            "Background": "#57a9a4",
            "Unclear": "#a9a1ab",
        },
        hole=0.5,
    )
    chart.update_traces(
        textinfo="percent",
        textposition="inside",
        hovertemplate="%{label}: %{value} contexts (%{percent})<extra></extra>",
    )
    chart.update_layout(
        height=440,
        showlegend=True,
        legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02),
        margin=dict(t=25, b=35, l=25, r=180),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#44233a"),
    )
    st.plotly_chart(chart, use_container_width=True, config={"displayModeBar": False})
    st.caption("Percentages are calculated from the citation contexts returned for this DOI, not from its total citation count.")

    st.info("The use classification is based only on the citation-context snippet shown below. It does not claim to have read the full citing article or paragraph.")
    query = st.text_input("Filter citation-context text", placeholder="For example: temperature")
    selected_category = st.selectbox(
        "Classification",
        ["All classifications", *CATEGORY_ORDER],
        help="Select a category to inspect the citation text and rule-based rationale behind that label.",
    )
    filtered = filter_contexts(contexts, query)
    if selected_category != "All classifications":
        filtered = [item for item in filtered if item["classification"] == selected_category]
    st.write(f"Showing **{len(filtered)}** context(s).")

    for item in filtered:
        with st.container(border=True):
            st.markdown(f"**{item['citing_paper_title']}** ({item.get('year') or 'year unknown'})")
            st.write(item["context"])
            st.caption(item.get("context_source", "Prepared citation-context snippet"))
            st.badge(f"{item['classification']} · {item['confidence']} confidence")
            with st.expander("Why was this classification assigned?"):
                st.write(item["rationale"])
                st.caption("This MVP is a transparent context classifier. Review the displayed original text before relying on its label.")
            intents = item.get("intents") or []
            if intents:
                st.caption("Semantic Scholar intent: " + ", ".join(intents))

    if not filtered:
        st.warning("No citation contexts match that filter.")

    with st.expander("Demo note"):
        st.write(
            "A citation context is a sentence supplied by the data source, not a full reading of the citing paper. "
            "An empty result means no context was returned, not necessarily that there are no citations. "
            "Classifications are a review aid, not a final scholarly judgment."
        )

    table = pd.DataFrame(filtered)
    st.download_button(
        "Download my results as CSV ♡",
        table.to_csv(index=False).encode("utf-8"),
        file_name="citation_contexts.csv",
        mime="text/csv",
        disabled=table.empty,
    )


if __name__ == "__main__":
    main()
