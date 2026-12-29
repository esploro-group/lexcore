#!/usr/bin/env python3
"""Verify lexcore's 17 CFR pins against official eCFR XML at two dates.

For every section in the lean-us-law identifier crosswalk, fetch the section XML from the
official eCFR versioner API at lexcore's pinned `as_of` date and at lean-us-law's eCFR
edition date, parse it with lexcore's existing eCFR parser, and compare the resulting
SHA-256 values with the pinned corpus.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from lexcore.ingest.sources.ecfr import parse_section_xml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CROSSWALK = REPO_ROOT / "docs/ecosystem/lean-us-law-crosswalk.json"
DEFAULT_REPORT = REPO_ROOT / "docs/ecosystem/lean-us-law-hashes.md"
DEFAULT_JSON_REPORT = REPO_ROOT / "docs/ecosystem/lean-us-law-hashes.json"
DEFAULT_CACHE_DIR = Path.home() / ".cache" / "lexcore" / "ecfr-versioner"

ECFR_FULL_URL = "https://www.ecfr.gov/api/versioner/v1/full/{date}/title-17.xml?section={section}"
ECFR_USER_AGENT = "lexcore-lean-us-law-hashes/1.0 (https://github.com/esploro-group/lexcore)"
POLITE_INTERVAL_SECONDS = 1.0

SAME_DATE_SAME_TEXT = "same date, same text"
SAME_DATE_DIFFERENT_TEXT = "same date, different text"
PINNED_ONLY_AT_AS_OF = "pinned only; missing from eCFR at lexcore as_of"
ONLY_IN_ECFR_AT_AS_OF = "only in eCFR at lexcore as_of"
NOT_PRESENT_AT_AS_OF = "not present at lexcore as_of"
SAME_TEXT_AT_BOTH_DATES = "same text at both dates"
DIFFERENT_EDITION = "different edition"
ONLY_IN_AS_OF_XML = "only in eCFR at lexcore as_of"
ONLY_IN_EDITION_XML = "only in eCFR at edition date"


@dataclass(frozen=True)
class SnapshotProvision:
    id: str
    sha256: str
    container: bool
    text_length: int


@dataclass(frozen=True)
class HashRow:
    subdivision_path: str
    pinned: SnapshotProvision | None
    as_of: SnapshotProvision | None
    edition: SnapshotProvision | None
    same_date_status: str
    edition_status: str


@dataclass(frozen=True)
class HashSection:
    section: str
    lexcore_document: str
    lexcore_as_of: str
    edition_date: str
    urls: dict[str, str]
    rows: tuple[HashRow, ...]
    counts: dict[str, int]


@dataclass(frozen=True)
class HashComparison:
    corpus_digest: str
    crosswalk_schema: str
    lean_us_law_repository: str
    lean_us_law_commit: str
    edition_date: str
    sections: tuple[HashSection, ...]
    summary: dict[str, Any]


def official_xml_url(section: str, date: str) -> str:
    return ECFR_FULL_URL.format(date=date, section=section)


def normalized_path(parts: list[str]) -> str:
    """Join lexcore path levels after stripping the eCFR parentheses."""
    return "/".join(re.sub(r"^\((.*)\)$", r"\1", part) for part in parts[1:])


def load_crosswalk(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "lexcore-lean-us-law-crosswalk/1":
        raise ValueError(f"unexpected crosswalk schema in {path}")
    return data


def load_pinned(corpus_dir: Path, section_ids: set[str]) -> dict[str, dict[str, SnapshotProvision]]:
    """Load the pinned 17 CFR provisions, keyed by section and normalised path."""
    manifest = json.loads((corpus_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    pinned: dict[str, dict[str, SnapshotProvision]] = {}
    for doc in manifest["docs"]:
        if doc.get("source") != "ecfr" or not doc.get("doc", "").startswith("17 CFR "):
            continue
        for line in (corpus_dir / doc["path"]).read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            section = row["path"][0]
            if section not in section_ids:
                continue
            path = normalized_path(row["path"])
            pinned.setdefault(section, {})[path] = SnapshotProvision(
                id=row["id"],
                sha256=row["sha256"],
                container=bool(row.get("container")),
                text_length=len(row.get("text", "")),
            )
    return pinned


def parse_snapshot(xml: bytes, date: str) -> dict[str, SnapshotProvision]:
    """Parse one eCFR section XML with lexcore's normal ingest and hashing path."""
    snapshot: dict[str, SnapshotProvision] = {}
    for row in parse_section_xml(xml, "17", date):
        path = normalized_path(row["path"])
        if path in snapshot:
            raise ValueError(f"duplicate provision path {path!r} in eCFR XML at {date}")
        snapshot[path] = SnapshotProvision(
            id=row["id"],
            sha256=row["sha256"],
            container=bool(row.get("container")),
            text_length=len(row.get("text", "")),
        )
    return snapshot


def fetch_xml(client: httpx.Client, section: str, date: str, cache_dir: Path) -> bytes:
    """Return cached official versioner XML, fetching once if necessary."""
    cache_file = cache_dir / section / f"{date}.xml"
    if cache_file.is_file():
        return cache_file.read_bytes()
    url = official_xml_url(section, date)
    for attempt in range(4):
        time.sleep(POLITE_INTERVAL_SECONDS)
        response = client.get(url)
        if response.status_code == 200:
            content = response.content
            if b"<DIV8" not in content:
                raise RuntimeError(f"eCFR returned no DIV8 XML for {url}")
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_bytes(content)
            return content
        if response.status_code in {429, 500, 502, 503, 504} and attempt < 3:
            time.sleep(5 * (attempt + 1))
            continue
        raise RuntimeError(f"eCFR returned {response.status_code} for {url}: {response.text[:300]}")
    raise RuntimeError(f"no eCFR XML after retries for {url}")


def _http_client() -> httpx.Client:
    return httpx.Client(
        headers={
            "User-Agent": ECFR_USER_AGENT,
            "Accept": "application/xml",
            "Accept-Encoding": "gzip, deflate",
        },
        follow_redirects=True,
        timeout=60,
    )


def _same_date_status(pinned: SnapshotProvision | None, as_of: SnapshotProvision | None) -> str:
    if pinned is not None and as_of is not None:
        return SAME_DATE_SAME_TEXT if pinned.sha256 == as_of.sha256 else SAME_DATE_DIFFERENT_TEXT
    if pinned is not None:
        return PINNED_ONLY_AT_AS_OF
    if as_of is not None:
        return ONLY_IN_ECFR_AT_AS_OF
    return NOT_PRESENT_AT_AS_OF


def _edition_status(as_of: SnapshotProvision | None, edition: SnapshotProvision | None) -> str:
    if as_of is not None and edition is not None:
        return SAME_TEXT_AT_BOTH_DATES if as_of.sha256 == edition.sha256 else DIFFERENT_EDITION
    if as_of is not None:
        return ONLY_IN_AS_OF_XML
    if edition is not None:
        return ONLY_IN_EDITION_XML
    return NOT_PRESENT_AT_AS_OF


def compare_section(
    entry: dict[str, Any],
    pinned: dict[str, SnapshotProvision],
    as_of: dict[str, SnapshotProvision],
    edition: dict[str, SnapshotProvision],
    *,
    edition_date: str,
) -> HashSection:
    """Build one section's three-way hash comparison."""
    section = entry["section"]
    paths = sorted(set(pinned) | set(as_of) | set(edition), key=lambda p: tuple(p.split("/")))
    rows: list[HashRow] = []
    for path in paths:
        pin_row = pinned.get(path)
        as_of_row = as_of.get(path)
        edition_row = edition.get(path)
        rows.append(
            HashRow(
                subdivision_path=path,
                pinned=pin_row,
                as_of=as_of_row,
                edition=edition_row,
                same_date_status=_same_date_status(pin_row, as_of_row),
                edition_status=_edition_status(as_of_row, edition_row),
            )
        )
    status_counts = Counter(row.same_date_status for row in rows)
    edition_counts = Counter(row.edition_status for row in rows)
    counts = {
        "pinned_identifiers": sum(row.pinned is not None for row in rows),
        "ecfr_at_lexcore_as_of_identifiers": sum(row.as_of is not None for row in rows),
        "ecfr_at_edition_identifiers": sum(row.edition is not None for row in rows),
        "same_date_same_text": status_counts[SAME_DATE_SAME_TEXT],
        "same_date_different_text": status_counts[SAME_DATE_DIFFERENT_TEXT],
        "same_text_at_both_dates": edition_counts[SAME_TEXT_AT_BOTH_DATES],
        "different_edition": edition_counts[DIFFERENT_EDITION],
        "as_of_missing_pinned_paths": sum(
            row.pinned is not None and row.as_of is None for row in rows
        ),
        "as_of_extra_paths": sum(row.pinned is None and row.as_of is not None for row in rows),
        "edition_missing_paths": sum(row.as_of is not None and row.edition is None for row in rows),
        "edition_extra_paths": sum(row.as_of is None and row.edition is not None for row in rows),
    }
    return HashSection(
        section=section,
        lexcore_document=entry["lexcore_document"],
        lexcore_as_of=entry["lexcore_as_of"],
        edition_date=edition_date,
        urls={
            "as_of": official_xml_url(section, entry["lexcore_as_of"]),
            "edition": official_xml_url(section, edition_date),
        },
        rows=tuple(rows),
        counts=counts,
    )


def summarize_sections(sections: tuple[HashSection, ...]) -> dict[str, Any]:
    totals: Counter[str] = Counter()
    for section in sections:
        totals.update(section.counts)
    return {
        "sections": len(sections),
        **{
            key: totals[key]
            for key in (
                "pinned_identifiers",
                "ecfr_at_lexcore_as_of_identifiers",
                "ecfr_at_edition_identifiers",
                "same_date_same_text",
                "same_date_different_text",
                "same_text_at_both_dates",
                "different_edition",
                "as_of_missing_pinned_paths",
                "as_of_extra_paths",
                "edition_missing_paths",
                "edition_extra_paths",
            )
        },
        "sections_with_same_date_different_text": sum(
            section.counts["same_date_different_text"] > 0 for section in sections
        ),
        "sections_with_different_edition": sum(
            section.counts["different_edition"] > 0 for section in sections
        ),
        "sections_with_path_set_differences": sum(
            any(
                section.counts[key] > 0
                for key in (
                    "as_of_missing_pinned_paths",
                    "as_of_extra_paths",
                    "edition_missing_paths",
                    "edition_extra_paths",
                )
            )
            for section in sections
        ),
    }


def build_hash_comparison(
    crosswalk: dict[str, Any],
    pinned_by_section: dict[str, dict[str, SnapshotProvision]],
    as_of_snapshots: dict[str, dict[str, SnapshotProvision]],
    edition_snapshots: dict[str, dict[str, SnapshotProvision]],
) -> HashComparison:
    edition_date = crosswalk["sources"]["lean_us_law"]["ecfr_edition"]
    sections = tuple(
        compare_section(
            entry,
            pinned_by_section[entry["section"]],
            as_of_snapshots[entry["section"]],
            edition_snapshots[entry["section"]],
            edition_date=edition_date,
        )
        for entry in crosswalk["sections"]
    )
    return HashComparison(
        corpus_digest=crosswalk["sources"]["lexcore"]["corpus_digest"],
        crosswalk_schema=crosswalk["schema"],
        lean_us_law_repository=crosswalk["sources"]["lean_us_law"]["repository"],
        lean_us_law_commit=crosswalk["sources"]["lean_us_law"]["commit"],
        edition_date=edition_date,
        sections=sections,
        summary=summarize_sections(sections),
    )


def collect_snapshots(
    crosswalk: dict[str, Any], cache_dir: Path
) -> tuple[dict[str, dict[str, SnapshotProvision]], dict[str, dict[str, SnapshotProvision]]]:
    edition_date = crosswalk["sources"]["lean_us_law"]["ecfr_edition"]
    as_of_snapshots: dict[str, dict[str, SnapshotProvision]] = {}
    edition_snapshots: dict[str, dict[str, SnapshotProvision]] = {}
    with _http_client() as client:
        for entry in crosswalk["sections"]:
            section = entry["section"]
            as_of = entry["lexcore_as_of"]
            as_of_snapshots[section] = parse_snapshot(
                fetch_xml(client, section, as_of, cache_dir), as_of
            )
            edition_snapshots[section] = parse_snapshot(
                fetch_xml(client, section, edition_date, cache_dir), edition_date
            )
    return as_of_snapshots, edition_snapshots


def hashes_json(comparison: HashComparison) -> dict[str, Any]:
    sections: list[dict[str, Any]] = []
    for section in comparison.sections:
        rows: list[dict[str, Any]] = []
        for row in section.rows:
            rows.append(
                {
                    "subdivision_path": row.subdivision_path,
                    "lexcore_id": row.pinned.id if row.pinned else None,
                    "pinned_sha256": row.pinned.sha256 if row.pinned else None,
                    "ecfr_at_lexcore_as_of_sha256": row.as_of.sha256 if row.as_of else None,
                    "ecfr_at_lean_us_law_edition_sha256": (
                        row.edition.sha256 if row.edition else None
                    ),
                    "same_date_status": row.same_date_status,
                    "edition_status": row.edition_status,
                }
            )
        sections.append(
            {
                "section": section.section,
                "lexcore_document": section.lexcore_document,
                "lexcore_as_of": section.lexcore_as_of,
                "lean_us_law_edition": section.edition_date,
                "urls": section.urls,
                "counts": section.counts,
                "rows": rows,
            }
        )
    return {
        "schema": "lexcore-lean-us-law-ecfr-hashes/1",
        "sources": {
            "crosswalk": {
                "file": "docs/ecosystem/lean-us-law-crosswalk.json",
                "schema": comparison.crosswalk_schema,
                "corpus_digest": comparison.corpus_digest,
            },
            "lean_us_law": {
                "repository": comparison.lean_us_law_repository,
                "commit": comparison.lean_us_law_commit,
                "ecfr_edition": comparison.edition_date,
                "source_hash": "not available from lean-us-law",
            },
            "ecfr_versioner": {
                "url_template": ECFR_FULL_URL,
                "user_agent": ECFR_USER_AGENT,
                "parser": "lexcore.ingest.sources.ecfr.parse_section_xml",
                "normalisation": "lexcore text_sha256 and lexcore-container/1 derived hashes",
            },
        },
        "summary": comparison.summary,
        "sections": sections,
    }


def _hash_finding(row: HashRow, section: HashSection) -> str:
    path = "section root" if not row.subdivision_path else f"`{row.subdivision_path}`"
    lines = [
        f"- `{section.section}` {path}:",
        f"  - pinned at `as_of` {section.lexcore_as_of}: "
        f"`{row.pinned.sha256 if row.pinned else 'missing'}`.",
    ]
    if row.as_of:
        lines.append(
            f"  - eCFR XML at lexcore `as_of` ({section.lexcore_as_of}): "
            f"`{row.as_of.sha256}`; container={row.as_of.container}, "
            f"{row.as_of.text_length} own-text characters."
        )
    else:
        lines.append("  - eCFR XML at lexcore `as_of`: missing.")
    if row.edition:
        lines.append(
            f"  - eCFR XML at lean-us-law edition ({section.edition_date}): "
            f"`{row.edition.sha256}`; container={row.edition.container}, "
            f"{row.edition.text_length} own-text characters."
        )
    else:
        lines.append("  - eCFR XML at lean-us-law edition: missing.")
    others = [other for other in section.rows if other.subdivision_path != row.subdivision_path]
    if others and all(other.edition_status == SAME_TEXT_AT_BOTH_DATES for other in others):
        lines.append(f"  - All {len(others)} other hashes in the section match at both dates.")
    return "\n".join(lines)


def render_markdown(comparison: HashComparison) -> str:
    summary = comparison.summary
    dates = sorted({section.lexcore_as_of for section in comparison.sections})
    date_range = dates[0] if len(dates) == 1 else f"{dates[0]} to {dates[-1]}"
    editions = sorted({section.edition_date for section in comparison.sections})
    section_word = "section" if summary["sections_with_different_edition"] == 1 else "sections"
    path_differences = sum(
        summary[key]
        for key in (
            "as_of_missing_pinned_paths",
            "as_of_extra_paths",
            "edition_missing_paths",
            "edition_extra_paths",
        )
    )
    lines = [
        "# lean-us-law follow-up: eCFR text hashes",
        "",
        "_Generated by `scripts/lean_us_law_hashes.py`; do not edit by hand._",
        "",
        f"- **Scope:** the {summary['sections']} 17 CFR sections in the "
        "[lean-us-law identifier crosswalk](lean-us-law-crosswalk.md), covering all "
        f"{summary['pinned_identifiers']} pinned provision identifiers.",
        f"- **lexcore corpus:** digest `{comparison.corpus_digest}`; pinned `as_of` dates "
        f"{date_range}.",
        f"- **lean-us-law:** commit `{comparison.lean_us_law_commit}`, eCFR edition "
        f"current to {', '.join(editions)}.",
        "- **eCFR source:** official versioner API "
        "`/api/versioner/v1/full/{date}/title-17.xml?section={section}` (not the website), "
        "parsed with lexcore's `parse_section_xml` and its existing whitespace-normalised "
        "SHA-256 and container hashing.",
        "- **lean-us-law source hash:** still **not available from lean-us-law**; this "
        "report compares lexcore pins with official eCFR XML at the two dates.",
        "",
        "The complete per-identifier hashes and statuses are in "
        "[lean-us-law-hashes.json](lean-us-law-hashes.json).",
        "",
        "## Result",
        "",
        f"- **Same date:** {summary['same_date_same_text']} of "
        f"{summary['pinned_identifiers']} pinned hashes reproduce from official eCFR XML at "
        f"lexcore's `as_of`; **{summary['same_date_different_text']} same date, different "
        "text**.",
        f"- **Editions:** {summary['same_text_at_both_dates']} of "
        f"{summary['ecfr_at_edition_identifiers']} identifiers have the same text at both "
        f"dates; **{summary['different_edition']} different edition** in "
        f"{summary['sections_with_different_edition']} {section_word}.",
        f"- **Path coverage across the dates:** {path_differences} path additions/removals "
        f"({summary['as_of_missing_pinned_paths']} pinned paths missing at the lexcore date, "
        f"{summary['as_of_extra_paths']} extra at that date, "
        f"{summary['edition_missing_paths']} missing at the edition date, "
        f"{summary['edition_extra_paths']} extra at that date).",
        "",
        "## By section",
        "",
        "| Section | lexcore `as_of` | Pinned IDs | eCFR at `as_of` | eCFR at edition | "
        "Same date, same text | Same date, different text | Same text at both dates | "
        "Different edition |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for section in comparison.sections:
        counts = section.counts
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{section.section}`",
                    section.lexcore_as_of,
                    str(counts["pinned_identifiers"]),
                    str(counts["ecfr_at_lexcore_as_of_identifiers"]),
                    str(counts["ecfr_at_edition_identifiers"]),
                    str(counts["same_date_same_text"]),
                    str(counts["same_date_different_text"]),
                    str(counts["same_text_at_both_dates"]),
                    str(counts["different_edition"]),
                ]
            )
            + " |"
        )

    lines.extend(["", "## Same date, different text", ""])
    same_date_differences = [
        (section, row)
        for section in comparison.sections
        for row in section.rows
        if row.same_date_status == SAME_DATE_DIFFERENT_TEXT
    ]
    if not same_date_differences:
        lines.append("None.")
    for section, row in same_date_differences:
        lines.append(_hash_finding(row, section))

    lines.extend(["", "## Different edition", ""])
    edition_differences = [
        (section, row)
        for section in comparison.sections
        for row in section.rows
        if row.edition_status == DIFFERENT_EDITION
    ]
    if not edition_differences:
        lines.append("None.")
    for section, row in edition_differences:
        if row.as_of and row.edition:
            if section.lexcore_as_of > section.edition_date:
                relation = (
                    f"lexcore's `as_of` ({section.lexcore_as_of}) is later than lean-us-law's "
                    f"edition date ({section.edition_date})"
                )
            else:
                relation = (
                    f"lexcore's `as_of` ({section.lexcore_as_of}) and lean-us-law's edition "
                    f"date ({section.edition_date}) are different dates"
                )
            lines.append(f"- **{relation}.**")
        lines.append(_hash_finding(row, section))

    lines.extend(
        [
            "",
            "## Regenerate",
            "",
            "The official versioner XML is fetched on demand and cached outside the repository. "
            "The default cache is `~/.cache/lexcore/ecfr-versioner`; pass `--cache-dir` to use "
            "another directory.",
            "",
            "```sh",
            "uv run python scripts/lean_us_law_hashes.py",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crosswalk", type=Path, default=DEFAULT_CROSSWALK)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--json-report", type=Path, default=DEFAULT_JSON_REPORT)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    args = parser.parse_args(argv)

    crosswalk = load_crosswalk(args.crosswalk)
    section_ids = {entry["section"] for entry in crosswalk["sections"]}
    pinned = load_pinned(REPO_ROOT / "corpus", section_ids)
    as_of_snapshots, edition_snapshots = collect_snapshots(crosswalk, args.cache_dir)
    comparison = build_hash_comparison(crosswalk, pinned, as_of_snapshots, edition_snapshots)

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.json_report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render_markdown(comparison), encoding="utf-8")
    args.json_report.write_text(
        json.dumps(hashes_json(comparison), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
