"""Load raw buyer search terms as semantic references only.

The loader intentionally returns no impressions, clicks, orders, rates, ranks,
or other performance fields. Terms are deduplicated so repeated rows cannot be
misread as demand volume.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List

import pandas as pd


_TEXT_COLUMN_ALIASES = {
    "customersearchterm",
    "customerquery",
    "searchterm",
    "searchquery",
    "query",
    "keyword",
    "term",
    "text",
    "用户搜索词",
    "客户搜索词",
    "搜索词",
    "搜索关键词",
    "搜索查询",
    "关键词",
    "查询词",
}


def _normalize_key(value: Any) -> str:
    text = str(value).strip().lower()
    return re.sub(r"[\s_\-./\\:：()（）]+", "", text)


def _normalize_term(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    text = re.sub(r"\s+", " ", str(value)).strip()
    if not text or text.lower() in {"nan", "none", "null", "n/a"}:
        return ""
    return text


def _terms_from_frame(frame: pd.DataFrame) -> Iterable[str]:
    matched_columns = [
        column for column in frame.columns
        if _normalize_key(column) in _TEXT_COLUMN_ALIASES
    ]
    if not matched_columns:
        raise ValueError(
            "No recognized search-term text column found. Expected a column such as "
            "'Customer Search Term', 'Search Term', 'Query', 'Keyword', '用户搜索词', "
            "'搜索词', or '关键词'."
        )

    for column in matched_columns:
        for value in frame[column].tolist():
            term = _normalize_term(value)
            if term:
                yield term


def _terms_from_json(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        term = _normalize_term(value)
        if term:
            yield term
        return

    if isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                term = _normalize_term(item)
                if term:
                    yield term
            elif isinstance(item, (dict, list)):
                yield from _terms_from_json(item)
        return

    if not isinstance(value, dict):
        return

    for key, item in value.items():
        normalized_key = _normalize_key(key)
        if normalized_key in _TEXT_COLUMN_ALIASES:
            if isinstance(item, str):
                term = _normalize_term(item)
                if term:
                    yield term
            elif isinstance(item, list):
                for nested in item:
                    if isinstance(nested, str):
                        term = _normalize_term(nested)
                        if term:
                            yield term
            continue

        if normalized_key in {"searchterms", "queries", "keywords", "terms"}:
            yield from _terms_from_json(item)
        elif isinstance(item, (dict, list)):
            # Recurse into row-like objects, but only recognized text keys emit values.
            yield from _terms_from_json(item)


def load_search_term_references(path: str | Path) -> List[Dict[str, str]]:
    """Return unique raw search terms without any performance data."""
    source_path = Path(path)
    if not source_path.exists():
        raise FileNotFoundError(f"Search-term reference file not found: {source_path}")

    suffix = source_path.suffix.lower()
    if suffix == ".csv":
        raw_terms = list(_terms_from_frame(pd.read_csv(source_path, dtype=str)))
    elif suffix in {".xlsx", ".xls"}:
        sheets = pd.read_excel(source_path, sheet_name=None, dtype=str)
        raw_terms = []
        errors = []
        for sheet_name, frame in sheets.items():
            try:
                raw_terms.extend(_terms_from_frame(frame))
            except ValueError as exc:
                errors.append(f"{sheet_name}: {exc}")
        if not raw_terms and errors:
            raise ValueError("; ".join(errors))
    elif suffix == ".txt":
        raw_terms = [
            _normalize_term(line)
            for line in source_path.read_text(encoding="utf-8-sig").splitlines()
        ]
        raw_terms = [
            term for term in raw_terms
            if term and _normalize_key(term) not in _TEXT_COLUMN_ALIASES
        ]
    elif suffix == ".json":
        payload = json.loads(source_path.read_text(encoding="utf-8-sig"))
        raw_terms = list(_terms_from_json(payload))
    else:
        raise ValueError("Search-term references support CSV, XLSX/XLS, TXT, or JSON files.")

    seen = set()
    references: List[Dict[str, str]] = []
    for term in raw_terms:
        normalized = _normalize_term(term)
        dedupe_key = normalized.casefold()
        if not normalized or dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        references.append({"term": normalized, "source": "user_search_term"})
    return references
