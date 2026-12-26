"""U.S. legal citation format check using eyecite and reporters-db.

Format only, unless a local CourtListener snapshot index is connected through
the HI_VIBES_COURTLISTENER_INDEX environment variable. This module never calls
an external API and never invents a case name, court, or date.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from eyecite import get_citations
from eyecite.models import (
    FullCaseCitation,
    FullJournalCitation,
    FullLawCitation,
    IdCitation,
    ShortCaseCitation,
    SupraCitation,
    UnknownCitation,
)
from reporters_db import EDITIONS, REPORTERS, VARIATIONS_ONLY

DISCLAIMER = (
    "Not legal advice. This check looks at citation format. It does not decide "
    "whether a case is good law, supports a sentence, or should be filed."
)
FORMAT_ONLY = (
    "Format-only check. No local CourtListener snapshot is connected, so this "
    "result does not say whether the cited case exists. Connect a local "
    "CourtListener snapshot index to add an existence lookup. See https://humanintheloop.bot."
)
HITL = "https://humanintheloop.bot"

FORM_VALID = "FORM_VALID"
REPORTER_MISMATCH = "REPORTER_MISMATCH"
MALFORMED = "MALFORMED"
SUSPICIOUS = "SUSPICIOUS"
UNSUPPORTED = "UNSUPPORTED_CITATION_TYPE"

MAX_TEXT = 64000
MAX_PAGE = 20000
EARLIEST_YEAR = 1600

_SERIES_RE = re.compile(r"\b\d(?:st|nd|rd|th|d)\b")
_REPORTER_HINT_RE = re.compile(r"\.|\d(?:st|nd|rd|th|d)\b")
_UNKNOWN_REPORTER_RE = re.compile(
    r"(?<![\w.])(?P<volume>\d{1,4})\s+"
    r"(?P<reporter>(?:[A-Z][A-Za-z.\d]{0,14}|\d(?:st|nd|rd|th|d))"
    r"(?:\s+(?:[A-Z][A-Za-z.\d]{0,14}|\d(?:st|nd|rd|th|d))){0,3})"
    r"\s+(?P<page>\d{1,6})(?![\w])"
)
_YEAR_AFTER_RE = re.compile(r"^\s*\((?:[^()]*?)(\d{4})\)")


def _norm_reporter(value: str) -> str:
    return re.sub(r"[\s.]", "", value or "").lower()


@lru_cache(maxsize=1)
def _known_reporters() -> dict[str, str]:
    known: dict[str, str] = {}
    for edition in EDITIONS:
        known[_norm_reporter(edition)] = edition
    for variation, canonical in VARIATIONS_ONLY.items():
        target = canonical if isinstance(canonical, str) else (canonical[0] if canonical else variation)
        known.setdefault(_norm_reporter(variation), target if isinstance(target, str) else variation)
    return known


def canonical_reporter(reporter: str) -> str | None:
    return _known_reporters().get(_norm_reporter(reporter))


def _year_of(value: Any) -> int | None:
    if value in (None, ""):
        return None
    match = re.match(r"(\d{4})", str(value))
    return int(match.group(1)) if match else None


@lru_cache(maxsize=1)
def _edition_dates() -> dict[str, tuple[int | None, int | None]]:
    out: dict[str, tuple[int | None, int | None]] = {}
    for records in REPORTERS.values():
        for record in records:
            for edition, meta in (record.get("editions") or {}).items():
                out[edition] = (_year_of(meta.get("start")), _year_of(meta.get("end")))
    return out


def _int_or_none(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _citation_type(cite: Any) -> str:
    if isinstance(cite, FullCaseCitation):
        return "full_case"
    if isinstance(cite, ShortCaseCitation):
        return "short_case"
    if isinstance(cite, IdCitation):
        return "id"
    if isinstance(cite, SupraCitation):
        return "supra"
    if isinstance(cite, FullLawCitation):
        return "statute"
    if isinstance(cite, FullJournalCitation):
        return "journal"
    if isinstance(cite, UnknownCitation):
        return "unknown"
    return type(cite).__name__


def _span(cite: Any) -> tuple[int | None, int | None]:
    try:
        start, end = cite.span()
        return int(start), int(end)
    except Exception:
        return None, None


def _year_after(text: str, end: int | None) -> str | None:
    if end is None:
        return None
    match = _YEAR_AFTER_RE.match(text[end : end + 40])
    return match.group(1) if match else None


def _check_form(volume: Any, reporter: str | None, page: Any, year: Any, current_year: int) -> tuple[str, list[str], str | None]:
    flags: list[str] = []
    vol = _int_or_none(volume)
    pg = _int_or_none(page)
    canonical = canonical_reporter(reporter or "")
    if canonical is None:
        return REPORTER_MISMATCH, ["reporter_not_in_reporters_db"], None
    malformed = False
    if vol is None or vol <= 0:
        flags.append("volume_missing_or_zero")
        malformed = True
    if pg is None or pg <= 0:
        flags.append("page_missing_or_zero")
        malformed = True
    if malformed:
        return MALFORMED, flags, None
    normalized = f"{vol} {canonical} {pg}"
    if pg > MAX_PAGE:
        flags.append("page_unusually_large")
    yr = _int_or_none(year)
    if year not in (None, "") and yr is None:
        flags.append("year_not_numeric")
    if yr is not None:
        if yr > current_year:
            flags.append("year_in_future")
        if yr < EARLIEST_YEAR:
            flags.append("year_before_published_reporters")
        start, end = _edition_dates().get(canonical, (None, None))
        if start is not None and yr < start - 1:
            if _SERIES_RE.search(canonical):
                flags.append("year_before_reporter_series_started")
            else:
                flags.append("year_before_reporter_start_noted")
        if end is not None and yr > end + 1:
            flags.append("year_after_reporter_ended")
    suspicious = any(
        flag in flags
        for flag in (
            "page_unusually_large",
            "year_not_numeric",
            "year_in_future",
            "year_before_published_reporters",
            "year_after_reporter_ended",
            "year_before_reporter_series_started",
        )
    )
    return (SUSPICIOUS if suspicious else FORM_VALID), flags, normalized


def _reporter_key(value: str | None) -> str:
    return re.sub(r"[\s.]", "", value or "").lower()


def _configured_index() -> Path | None:
    raw = os.environ.get("HI_VIBES_COURTLISTENER_INDEX", "").strip()
    if not raw or raw.lower() in {"none", "off", "0"}:
        return None
    return Path(raw)


def _open_index(path: Path) -> sqlite3.Connection | None:
    if not path.is_file():
        return None
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "citations" not in tables:
            conn.close()
            return None
        cols = {row[1] for row in conn.execute("PRAGMA table_info(citations)")}
        if not {"volume", "page"}.issubset(cols):
            conn.close()
            return None
        if "reporter_key" not in cols and "reporter" not in cols:
            conn.close()
            return None
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error:
        return None


def _snapshot_meta(conn: sqlite3.Connection) -> dict[str, str]:
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "meta" not in tables:
        return {}
    try:
        return {str(k): str(v) for k, v in conn.execute("SELECT key, value FROM meta")}
    except sqlite3.Error:
        return {}


def _lookup(conn: sqlite3.Connection, volume: Any, reporter: str | None, canonical: str | None, page: Any) -> list[dict[str, Any]]:
    vol = _int_or_none(volume)
    pg = _int_or_none(page)
    if vol is None or pg is None:
        return []
    cols = {row[1] for row in conn.execute("PRAGMA table_info(citations)")}
    keys = {_reporter_key(reporter), _reporter_key(canonical)}
    keys.discard("")
    if "reporter_key" in cols:
        key_col = "reporter_key"
    else:
        key_col = "reporter"
    select_cols = [c for c in ("case_name", "court_name", "date_filed", "cluster_id", "reporter") if c in cols]
    extra = (", " + ", ".join(select_cols)) if select_cols else ""
    placeholders = ",".join("?" for _ in keys) or "?"
    params: list[Any] = [str(vol), str(pg), *(sorted(keys) or [""])]
    sql = (
        f"SELECT volume, page{extra} FROM citations "
        f"WHERE CAST(volume AS TEXT) = ? AND CAST(page AS TEXT) = ? AND lower(replace(replace({key_col}, ' ', ''), '.', '')) IN ({placeholders}) "
        "LIMIT 5"
    )
    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.Error:
        return []
    matches = []
    for row in rows:
        item = {key: row[key] for key in row.keys()}
        matches.append(item)
    return matches


def _sha256_json(value: Any) -> str:
    blob = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def check_legal_citation_format(text: str) -> dict[str, Any]:
    """Extract and normalize U.S. legal citations and flag format problems."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if not text.strip():
        raise ValueError("text must not be empty")
    if len(text) > MAX_TEXT:
        raise ValueError(f"text is limited to {MAX_TEXT} characters")

    current_year = datetime.now(timezone.utc).year
    found: list[tuple[int, dict[str, Any]]] = []
    covered: list[tuple[int, int]] = []

    for cite in get_citations(text):
        start, end = _span(cite)
        if start is not None and end is not None:
            covered.append((start, end))
        ctype = _citation_type(cite)
        groups = getattr(cite, "groups", {}) or {}
        matched = cite.matched_text()
        if ctype in ("full_case", "short_case"):
            year = _year_after(text, end)
            status, flags, normalized = _check_form(
                groups.get("volume"), groups.get("reporter"), groups.get("page"), year, current_year
            )
            if ctype == "short_case":
                flags = flags + ["short_form_not_resolved_to_full_citation"]
            found.append(
                (
                    start or 0,
                    {
                        "citation": matched,
                        "citation_type": ctype,
                        "volume": str(groups.get("volume")) if groups.get("volume") not in (None, "") else None,
                        "reporter": groups.get("reporter"),
                        "canonical_reporter": canonical_reporter(groups.get("reporter") or ""),
                        "page": str(groups.get("page")) if groups.get("page") not in (None, "") else None,
                        "year": year,
                        "normalized_citation": normalized,
                        "status": status,
                        "flags": flags,
                        "existence_check": "NOT_CHECKED",
                        "matches": [],
                    },
                )
            )
        else:
            found.append(
                (
                    start or 0,
                    {
                        "citation": matched,
                        "citation_type": ctype,
                        "volume": None,
                        "reporter": groups.get("reporter"),
                        "canonical_reporter": None,
                        "page": None,
                        "year": None,
                        "normalized_citation": None,
                        "status": UNSUPPORTED,
                        "flags": [f"unsupported_{ctype}"],
                        "existence_check": "NOT_CHECKED",
                        "matches": [],
                    },
                )
            )

    for match in _UNKNOWN_REPORTER_RE.finditer(text):
        s, e = match.start(), match.end()
        if any(not (e <= cs or s >= ce) for cs, ce in covered):
            continue
        reporter = match.group("reporter").strip()
        if not _REPORTER_HINT_RE.search(reporter):
            continue
        if canonical_reporter(reporter) is not None:
            continue
        covered.append((s, e))
        found.append(
            (
                s,
                {
                    "citation": match.group(0),
                    "citation_type": "citation_like",
                    "volume": match.group("volume"),
                    "reporter": reporter,
                    "canonical_reporter": None,
                    "page": match.group("page"),
                    "year": _year_after(text, e),
                    "normalized_citation": None,
                    "status": REPORTER_MISMATCH,
                    "flags": ["reporter_not_in_reporters_db", "not_extracted_by_eyecite"],
                    "existence_check": "NOT_CHECKED",
                    "matches": [],
                },
            )
        )

    found.sort(key=lambda item: item[0])
    results = [item[1] for item in found]

    index_path = _configured_index()
    conn = _open_index(index_path) if index_path else None
    snapshot_connected = conn is not None
    snapshot_meta: dict[str, str] = {}
    if conn is not None:
        snapshot_meta = _snapshot_meta(conn)
        for item in results:
            if item["status"] not in (FORM_VALID, SUSPICIOUS):
                continue
            matches = _lookup(conn, item["volume"], item["reporter"], item["canonical_reporter"], item["page"])
            item["matches"] = matches
            item["existence_check"] = "FOUND_IN_SNAPSHOT" if matches else "NOT_FOUND_IN_SNAPSHOT"
        conn.close()

    counts: dict[str, int] = {}
    for item in results:
        counts[item["status"]] = counts.get(item["status"], 0) + 1

    input_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    receipt_body = {
        "input_sha256": input_sha256,
        "result_sha256": _sha256_json(results),
        "check_type": "citation_format" if not snapshot_connected else "citation_format_plus_local_snapshot",
        "snapshot_connected": snapshot_connected,
        "status_counts": counts,
    }
    receipt_sha256 = _sha256_json(receipt_body)

    if snapshot_connected:
        scope_note = (
            "A local CourtListener snapshot index is connected. A miss means the citation was not found in that snapshot, not that the case does not exist."
        )
    else:
        scope_note = FORMAT_ONLY
        if index_path is not None:
            scope_note = (
                "Format-only check. HI_VIBES_COURTLISTENER_INDEX was set, but that file is not a readable CourtListener snapshot index, so existence was not checked. "
                + FORMAT_ONLY
            )

    return {
        "tool": "check_legal_citation_format",
        "check_type": receipt_body["check_type"],
        "snapshot_connected": snapshot_connected,
        "snapshot": {
            "snapshot_date": snapshot_meta.get("snapshot_date"),
            "index_snapshot_id": snapshot_meta.get("index_snapshot_id"),
        }
        if snapshot_connected
        else None,
        "citation_count": len(results),
        "status_counts": counts,
        "citations": results,
        "receipt": {
            **receipt_body,
            "receipt_sha256": receipt_sha256,
            "algorithm": "SHA-256 of canonical JSON (sorted keys, no extra whitespace) of input_sha256, result_sha256, check_type, snapshot_connected, and status_counts",
        },
        "scope_note": scope_note,
        "disclaimer": DISCLAIMER,
        "learn_more": HITL,
    }
