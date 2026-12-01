"""Read Zotero reference exports for the in-app reference picker."""

from __future__ import annotations

import csv
from io import StringIO

import pandas as pd


LIBRARY_COLUMNS = ["Key", "Item Type", "Publication Year", "Author", "Title", "DOI", "Abstract Note"]


def _rows_from_export(text: str) -> tuple[list[str], list[list[str]]]:
    """Handle both standard CSV and Zotero's semicolon-wrapped CSV export."""
    standard_rows = list(csv.reader(StringIO(text)))
    if standard_rows and "DOI" in standard_rows[0]:
        return standard_rows[0], standard_rows[1:]

    wrapped_rows = list(csv.reader(StringIO(text), delimiter=";"))
    inner_rows = [next(csv.reader([row[0]])) for row in wrapped_rows if row and row[0]]
    return inner_rows[0], inner_rows[1:]


def load_reference_library(text: str) -> pd.DataFrame:
    """Return the useful fields from a Zotero CSV export."""
    header, rows = _rows_from_export(text.lstrip("\ufeff"))
    library = pd.DataFrame(rows, columns=header).reindex(columns=LIBRARY_COLUMNS, fill_value="")
    library = library[library["Title"].fillna("").str.strip().ne("")].copy()
    library["DOI"] = library["DOI"].fillna("").str.strip()
    library["Publication Year"] = library["Publication Year"].fillna("").str.strip()
    library["display_label"] = library.apply(
        lambda row: f"{row['Title']} ({row['Publication Year'] or 'n.d.'})" if row["DOI"] else f"{row['Title']} ({row['Publication Year'] or 'n.d.'}) — no DOI",
        axis=1,
    )
    return library.reset_index(drop=True)
