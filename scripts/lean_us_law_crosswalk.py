#!/usr/bin/env python3
"""Cross-reference lexcore's pinned 17 CFR identifiers with lean-us-law.

The comparison is deliberately identifier-only. lean-us-law's generated `Sec` values
carry an identifier, a status and subdivision paths, but no source-text hash, so every
hash row is reported as unavailable rather than omitted.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = REPO_ROOT / "docs" / "ecosystem" / "lean-us-law-crosswalk.md"
DEFAULT_JSON_REPORT = REPO_ROOT / "docs" / "ecosystem" / "lean-us-law-crosswalk.json"

LEAN_US_LAW_REPOSITORY = "https://github.com/lexifina/lean-us-law"
LEAN_US_LAW_COMMIT = "07d1dc154aefdea4e156a0fdb794ed8ac71d43cc"
LEAN_US_LAW_ECFR_EDITION = "2026-12-03"
SOURCE_HASH_UNAVAILABLE = "not available from lean-us-law"
SCHEMA = "lexcore-lean-us-law-crosswalk/1"

MATCH = "match"
LEXCORE_ONLY_ANNOTATION = "lexcore-only-annotation"
LEXCORE_ONLY_STRUCTURAL = "lexcore-only-structural"
LEAN_US_LAW_ONLY = "lean-us-law-only"

SECTION_RE = re.compile(
    r'noncomputable def «([^»]+)» : Sec := ⟨"([^"]+)", \.([A-Za-z]+), \[(.*?)\]⟩',
    re.DOTALL,
)
SUBDIVISION_RE = re.compile(r'\("([^"]*)", \.([A-Za-z]+)\)')


@dataclass
class LexProvision:
    id: str
    kind: str


@dataclass
class LexSection:
    section: str
    document: str
    as_of: str | None
    provisions: dict[str, LexProvision]


@dataclass(frozen=True)
class LeanSection:
    canonical_id: str
    name: str
    source_file: str
    status: str
    subdivisions: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class CrosswalkRow:
    subdivision_path: str
    lexcore_id: str | None
    lean_us_law_id: str | None
    lean_us_law_status: str | None
    result: str
    annotation_kind: str | None = None


@dataclass
class SectionCrosswalk:
    lexcore: LexSection
    lean_us_law: LeanSection | None
    rows: tuple[CrosswalkRow, ...]
    duplicate_designations: tuple[str, ...]
    counts: dict[str, int]


@dataclass
class Crosswalk:
    corpus_digest: str
    lean_source_files: tuple[str, ...]
    sections: tuple[SectionCrosswalk, ...]
    summary: dict[str, Any]


def clean_segment(part: str) -> str:
    """Remove the parentheses around a lexcore eCFR path segment."""
    match = re.fullmatch(r"\(([^()]+)\)", part)
    return match.group(1) if match else part


def annotation_kind(path: str) -> str | None:
    """Classify a lexcore-only path that is not a subdivision designation."""
    for segment in path.split("/"):
        if segment.startswith("def:"):
            return "definition"
        if segment == "instruction" or segment.startswith("instruction-"):
            return "instruction"
        if segment in {"note", "preliminary-note"} or segment.startswith("note-"):
            return "note"
    return None


def section_sort_key(section: str) -> tuple[int, str]:
    match = re.match(r"\d+", section)
    return (int(match.group()) if match else 10**9, section)


def path_sort_key(path: str) -> tuple[str, ...]:
    return tuple(path.split("/")) if path else ()


def load_lexcore(corpus_dir: Path) -> tuple[dict[str, LexSection], str]:
    """Load the pinned 17 CFR provisions keyed by their section number."""
    manifest = json.loads((corpus_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    sections: dict[str, LexSection] = {}
    for doc in manifest["docs"]:
        if doc.get("source") != "ecfr" or not doc.get("doc", "").startswith("17 CFR "):
            continue
        corpus_file = corpus_dir / doc["path"]
        for line in corpus_file.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            parts = row["path"]
            top = parts[0]
            if top not in sections:
                sections[top] = LexSection(
                    section=top,
                    document=doc["doc"],
                    as_of=doc.get("as_of"),
                    provisions={},
                )
            subpath = "/".join(clean_segment(part) for part in parts[1:])
            sections[top].provisions[subpath] = LexProvision(id=row["id"], kind=row["kind"])
    return sections, str(manifest["corpus_digest"])


def parse_lean_sections(text: str, source_file: str) -> list[LeanSection]:
    """Parse the generated `Sec` definitions from one lean-us-law module."""
    raw_definitions = text.count(": Sec :=")
    matches = list(SECTION_RE.finditer(text))
    if len(matches) != raw_definitions:
        raise ValueError(
            f"{source_file}: parsed {len(matches)} of {raw_definitions} Sec definitions"
        )
    sections: list[LeanSection] = []
    seen: set[str] = set()
    for match in matches:
        name, canonical_id, status, subdivisions = match.groups()
        if canonical_id in seen:
            raise ValueError(f"{source_file}: duplicate section id {canonical_id}")
        seen.add(canonical_id)
        sections.append(
            LeanSection(
                canonical_id=canonical_id,
                name=name,
                source_file=source_file,
                status=status,
                subdivisions=tuple(SUBDIVISION_RE.findall(subdivisions)),
            )
        )
    return sections


def _lean_file_sort_key(path: Path) -> tuple[int, int | str]:
    suffix = path.stem[1:]
    return (0, int(suffix)) if suffix.isdigit() else (1, path.name)


def load_lean_us_law(root: Path) -> tuple[dict[str, LeanSection], tuple[str, ...]]:
    """Load every `UsLaw/Cfr/T17/S*.lean` section definition from a checkout."""
    title_dir = root / "UsLaw" / "Cfr" / "T17"
    files = sorted(title_dir.glob("S*.lean"), key=_lean_file_sort_key)
    if not files:
        raise ValueError(f"no UsLaw/Cfr/T17/S*.lean modules under {root}")
    sections: dict[str, LeanSection] = {}
    source_files: list[str] = []
    for path in files:
        relative = f"UsLaw/Cfr/T17/{path.name}"
        source_files.append(relative)
        for section in parse_lean_sections(path.read_text(encoding="utf-8"), relative):
            if section.canonical_id in sections:
                raise ValueError(f"duplicate section id {section.canonical_id}")
            sections[section.canonical_id] = section
    return sections, tuple(source_files)


def _join_statuses(statuses: list[str]) -> str:
    return ", ".join(sorted(set(statuses)))


def build_crosswalk(
    lex_sections: dict[str, LexSection],
    lean_sections: dict[str, LeanSection],
    *,
    corpus_digest: str,
    lean_source_files: tuple[str, ...],
) -> Crosswalk:
    section_rows: list[SectionCrosswalk] = []
    for lex_section in sorted(
        lex_sections.values(), key=lambda section: section_sort_key(section.section)
    ):
        canonical_id = f"/us/cfr/t17/s{lex_section.section}"
        lean_section = lean_sections.get(canonical_id)
        lean_by_path: dict[str, list[str]] = {}
        if lean_section is not None:
            lean_by_path[""] = [lean_section.status]
            for path, status in lean_section.subdivisions:
                lean_by_path.setdefault(path, []).append(status)
        duplicates = tuple(
            sorted(path for path, statuses in lean_by_path.items() if len(statuses) > 1)
        )

        rows: list[CrosswalkRow] = []
        for path in sorted(lex_section.provisions, key=path_sort_key):
            provisions = lex_section.provisions[path]
            if path in lean_by_path:
                rows.append(
                    CrosswalkRow(
                        subdivision_path=path,
                        lexcore_id=provisions.id,
                        lean_us_law_id=canonical_id,
                        lean_us_law_status=_join_statuses(lean_by_path[path]),
                        result=MATCH,
                    )
                )
            else:
                kind = annotation_kind(path)
                rows.append(
                    CrosswalkRow(
                        subdivision_path=path,
                        lexcore_id=provisions.id,
                        lean_us_law_id=None,
                        lean_us_law_status=None,
                        result=LEXCORE_ONLY_ANNOTATION if kind else LEXCORE_ONLY_STRUCTURAL,
                        annotation_kind=kind,
                    )
                )
        for path in sorted(set(lean_by_path) - set(lex_section.provisions), key=path_sort_key):
            rows.append(
                CrosswalkRow(
                    subdivision_path=path,
                    lexcore_id=None,
                    lean_us_law_id=canonical_id,
                    lean_us_law_status=_join_statuses(lean_by_path[path]),
                    result=LEAN_US_LAW_ONLY,
                )
            )
        rows.sort(key=lambda row: path_sort_key(row.subdivision_path))
        counts = Counter(row.result for row in rows)
        section_rows.append(
            SectionCrosswalk(
                lexcore=lex_section,
                lean_us_law=lean_section,
                rows=tuple(rows),
                duplicate_designations=duplicates,
                counts={
                    "lexcore_identifiers": sum(row.lexcore_id is not None for row in rows),
                    "lean_us_law_identifiers": sum(row.lean_us_law_id is not None for row in rows),
                    "matched_identifiers": counts[MATCH],
                    "lexcore_only_annotations": counts[LEXCORE_ONLY_ANNOTATION],
                    "lexcore_only_structural": counts[LEXCORE_ONLY_STRUCTURAL],
                    "lean_us_law_only": counts[LEAN_US_LAW_ONLY],
                },
            )
        )

    totals: Counter[str] = Counter()
    for section in section_rows:
        totals.update(section.counts)
    annotation_counts = Counter(
        row.annotation_kind
        for section in section_rows
        for row in section.rows
        if row.annotation_kind is not None
    )
    section_statuses = Counter(
        section.lean_us_law.status for section in section_rows if section.lean_us_law is not None
    )
    matched_statuses = Counter(
        row.lean_us_law_status
        for section in section_rows
        for row in section.rows
        if row.result == MATCH
    )
    sections_with_structural_divergence = 0
    sections_with_annotation_only_extras = 0
    sections_identical = 0
    sections_with_non_inforce_matches = 0
    for section in section_rows:
        counts = section.counts
        structural = (
            counts["lexcore_only_structural"] > 0
            or counts["lean_us_law_only"] > 0
            or bool(section.duplicate_designations)
        )
        if structural:
            sections_with_structural_divergence += 1
        elif counts["lexcore_only_annotations"] > 0:
            sections_with_annotation_only_extras += 1
        elif section.lean_us_law is not None:
            sections_identical += 1
        if any(row.result == MATCH and row.lean_us_law_status != "inForce" for row in section.rows):
            sections_with_non_inforce_matches += 1

    summary: dict[str, Any] = {
        "sections": len(section_rows),
        "shared_section_ids": sum(section.lean_us_law is not None for section in section_rows),
        **dict(totals),
        "duplicate_designations": sum(
            len(section.duplicate_designations) for section in section_rows
        ),
        "sections_identical": sections_identical,
        "sections_with_annotation_only_extras": sections_with_annotation_only_extras,
        "sections_with_structural_divergence": sections_with_structural_divergence,
        "sections_with_non_inforce_matches": sections_with_non_inforce_matches,
        "annotation_kinds": dict(sorted(annotation_counts.items())),
        "lean_us_law_section_statuses": dict(sorted(section_statuses.items())),
        "matched_lean_us_law_statuses": dict(sorted(matched_statuses.items())),
    }
    return Crosswalk(
        corpus_digest=corpus_digest,
        lean_source_files=lean_source_files,
        sections=tuple(section_rows),
        summary=summary,
    )


def _status_counts(counts: dict[str, int]) -> str:
    return ", ".join(f"`{status}` {count}" for status, count in sorted(counts.items())) or "none"


def crosswalk_json(crosswalk: Crosswalk) -> dict[str, Any]:
    sections: list[dict[str, Any]] = []
    for section in crosswalk.sections:
        lean = section.lean_us_law
        entries: list[dict[str, Any]] = []
        for row in section.rows:
            entry: dict[str, Any] = {
                "subdivision_path": row.subdivision_path,
                "lexcore_id": row.lexcore_id,
                "lean_us_law_id": row.lean_us_law_id,
                "lean_us_law_status": row.lean_us_law_status,
                "source_hash": SOURCE_HASH_UNAVAILABLE,
                "result": row.result,
            }
            if row.annotation_kind is not None:
                entry["annotation_kind"] = row.annotation_kind
            entries.append(entry)
        sections.append(
            {
                "section": section.lexcore.section,
                "lexcore_document": section.lexcore.document,
                "lexcore_as_of": section.lexcore.as_of,
                "lean_us_law_file": lean.source_file if lean is not None else None,
                "lean_us_law_id": lean.canonical_id if lean is not None else None,
                "lean_us_law_status": lean.status if lean is not None else None,
                "source_hash": SOURCE_HASH_UNAVAILABLE,
                "duplicate_designations": list(section.duplicate_designations),
                "counts": section.counts,
                "entries": entries,
            }
        )
    return {
        "schema": SCHEMA,
        "sources": {
            "lexcore": {
                "manifest": "corpus/MANIFEST.json",
                "corpus_digest": crosswalk.corpus_digest,
                "note": "lexcore does not record an in-force status for these pins",
            },
            "lean_us_law": {
                "repository": LEAN_US_LAW_REPOSITORY,
                "commit": LEAN_US_LAW_COMMIT,
                "ecfr_edition": LEAN_US_LAW_ECFR_EDITION,
                "files": list(crosswalk.lean_source_files),
            },
            "source_hashes": SOURCE_HASH_UNAVAILABLE,
        },
        "summary": crosswalk.summary,
        "sections": sections,
    }


def _paths_for(section: SectionCrosswalk, result: str) -> str:
    paths = [row.subdivision_path for row in section.rows if row.result == result]
    return ", ".join(f"`{path}`" for path in paths)


def render_markdown(crosswalk: Crosswalk) -> str:
    summary = crosswalk.summary
    annotation_kinds = ", ".join(
        f"{kind}: {count}" for kind, count in summary["annotation_kinds"].items()
    )
    lines = [
        "# lean-us-law identifier crosswalk",
        "",
        "_Generated by `scripts/lean_us_law_crosswalk.py`; do not edit by hand._",
        "",
        f"- **lexcore:** corpus digest `{crosswalk.corpus_digest}`.",
        f"- **lean-us-law:** commit `{LEAN_US_LAW_COMMIT}`, eCFR edition current to "
        f"{LEAN_US_LAW_ECFR_EDITION}; source files `UsLaw/Cfr/T17/S*.lean`.",
        "- **Status:** the reported status is lean-us-law's; lexcore's corpus does not "
        "record an in-force field.",
        f"- **Source hashes:** **{SOURCE_HASH_UNAVAILABLE}** for every entry. This "
        "identifier crosswalk does not compare legal text and makes no hash claim.",
        "",
        "The complete per-identifier mapping is in "
        "[lean-us-law-crosswalk.json](lean-us-law-crosswalk.json). lexcore path segments "
        "such as `(a)/(1)` are normalised to `a/1` for comparison.",
        "",
        "The follow-up [eCFR hash comparison](lean-us-law-hashes.md) verifies those pinned "
        "identifiers against official eCFR versioner XML at the lexcore `as_of` and "
        "lean-us-law edition dates.",
        "",
        "## Result",
        "",
        f"- **{summary['shared_section_ids']} of {summary['sections']}** lexcore "
        "17 CFR section identifiers have an exact lean-us-law section id.",
        f"- **{summary['matched_identifiers']} of {summary['lexcore_identifiers']}** "
        "lexcore identifiers (section roots plus subdivision paths) match exactly; "
        f"lean-us-law has **{summary['lean_us_law_identifiers']}** comparable identifiers.",
        f"- **{summary['lexcore_only_structural']}** structural subdivision paths occur "
        f"only in lexcore, and **{summary['lean_us_law_only']}** occur only in "
        "lean-us-law.",
        f"- **{summary['lexcore_only_annotations']}** further lexcore rows are "
        f"annotations or named definitions rather than subdivision paths ({annotation_kinds}).",
        f"- **{summary['sections_identical']}** of {summary['sections']} sections "
        "match identically; "
        f"**{summary['sections_with_annotation_only_extras']}** have annotation-only "
        f"extras and **{summary['sections_with_structural_divergence']}** have "
        "structural path differences.",
        "- lean-us-law section statuses: "
        f"{_status_counts(summary['lean_us_law_section_statuses'])}; "
        "matched identifiers: "
        f"{_status_counts(summary['matched_lean_us_law_statuses'])}. "
        "Duplicate subdivision designations among the shared sections: "
        f"**{summary['duplicate_designations']}**.",
        "",
        "## By section",
        "",
        "Counts include each section root. *Annotations* are lexcore-only note, "
        "instruction and named-definition rows; *structural* means all other "
        "lexcore-only rows.",
        "",
        "| Section | lean-us-law id | Lean status | Lexcore IDs | Lean IDs | Matched | "
        "Annotations | Structural lexcore-only | Lean-only | Source hash |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for section in crosswalk.sections:
        lean = section.lean_us_law
        counts = section.counts
        lean_id = f"`{lean.canonical_id}`" if lean is not None else "—"
        status = lean.status if lean is not None else "—"
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{section.lexcore.section}`",
                    lean_id,
                    status,
                    str(counts["lexcore_identifiers"]),
                    str(counts["lean_us_law_identifiers"]),
                    str(counts["matched_identifiers"]),
                    str(counts["lexcore_only_annotations"]),
                    str(counts["lexcore_only_structural"]),
                    str(counts["lean_us_law_only"]),
                    SOURCE_HASH_UNAVAILABLE,
                ]
            )
            + " |"
        )

    structural_sections = [
        section
        for section in crosswalk.sections
        if section.counts["lexcore_only_structural"] > 0
        or section.counts["lean_us_law_only"] > 0
        or section.duplicate_designations
    ]
    lines.extend(["", "## Structural divergences", ""])
    if not structural_sections:
        lines.append("None.")
    for section in structural_sections:
        lines.extend(
            [
                f"### {section.lexcore.section}",
                "",
                f"- lexcore document: `{section.lexcore.document}`; `as_of` "
                f"{section.lexcore.as_of or 'unknown'}; lean-us-law "
                f"`{section.lean_us_law.canonical_id if section.lean_us_law else 'missing'}`.",
            ]
        )
        if section.counts["lexcore_only_structural"]:
            lines.append(
                f"- lexcore-only structural paths: {_paths_for(section, LEXCORE_ONLY_STRUCTURAL)}."
            )
        if section.counts["lean_us_law_only"]:
            lines.append(f"- lean-us-law-only paths: {_paths_for(section, LEAN_US_LAW_ONLY)}.")
        if section.duplicate_designations:
            duplicates = ", ".join(f"`{path}`" for path in section.duplicate_designations)
            lines.append(f"- duplicate lean-us-law designations: {duplicates}.")
        if section.counts["lexcore_only_annotations"]:
            lines.append(
                f"- lexcore also has {section.counts['lexcore_only_annotations']} "
                "annotation/definition-only rows, listed in the JSON crosswalk."
            )
        lines.append("")

    lines.extend(["## Lexcore-only annotations and definitions", ""])
    annotation_sections = [
        section for section in crosswalk.sections if section.counts["lexcore_only_annotations"] > 0
    ]
    if not annotation_sections:
        lines.append("None.")
    else:
        lines.extend(
            [
                "These rows have no lean-us-law subdivision counterpart. Full lexcore ids "
                "and normalised paths are in the JSON crosswalk.",
                "",
                "| Section | Notes | Instructions | Definitions | Total |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for section in annotation_sections:
            kinds = Counter(
                row.annotation_kind for row in section.rows if row.annotation_kind is not None
            )
            lines.append(
                f"| `{section.lexcore.section}` | {kinds['note']} | "
                f"{kinds['instruction']} | {kinds['definition']} | "
                f"{sum(kinds.values())} |"
            )

    lines.extend(
        [
            "",
            "## Regenerate",
            "",
            "Check out [lean-us-law at the recorded commit]"
            f"({LEAN_US_LAW_REPOSITORY}/tree/{LEAN_US_LAW_COMMIT}), then run:",
            "",
            "```sh",
            "uv run python scripts/lean_us_law_crosswalk.py --lean-us-law /path/to/lean-us-law",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lean-us-law",
        type=Path,
        required=True,
        help="checkout of lexifina/lean-us-law at the recorded commit",
    )
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--json-report", type=Path, default=DEFAULT_JSON_REPORT)
    args = parser.parse_args(argv)

    lex_sections, corpus_digest = load_lexcore(REPO_ROOT / "corpus")
    lean_sections, lean_files = load_lean_us_law(args.lean_us_law)
    crosswalk = build_crosswalk(
        lex_sections,
        lean_sections,
        corpus_digest=corpus_digest,
        lean_source_files=lean_files,
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.json_report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render_markdown(crosswalk), encoding="utf-8")
    args.json_report.write_text(
        json.dumps(crosswalk_json(crosswalk), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
