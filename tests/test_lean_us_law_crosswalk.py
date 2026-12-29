"""Tests for the lean-us-law identifier crosswalk generator."""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest

from .conftest import REPO

_SPEC = importlib.util.spec_from_file_location(
    "lean_us_law_crosswalk", REPO / "scripts/lean_us_law_crosswalk.py"
)
assert _SPEC is not None and _SPEC.loader is not None
crosswalk = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = crosswalk
_SPEC.loader.exec_module(crosswalk)


def _section(section: str, paths: list[str], document: str = "17 CFR 230.500"):
    return crosswalk.LexSection(
        section=section,
        document=document,
        as_of="2024-01-01",
        provisions={
            path: crosswalk.LexProvision(
                id=f"ecfr:17-CFR-{section}" + (f"[{path}]" if path else ""),
                kind="rule",
            )
            for path in paths
        },
    )


def _lean(section: str, status: str = "inForce", subdivisions=()):
    return crosswalk.LeanSection(
        canonical_id=f"/us/cfr/t17/s{section}",
        name=f"s{section}",
        source_file="S0.lean",
        status=status,
        subdivisions=tuple(subdivisions),
    )


def _fixture_crosswalk():
    lex_sections = {
        "230.500": _section("230.500", ["", "a", "a/note", "b", "def:emergency"]),
        "230.501": _section("230.501", ["", "a"], "17 CFR 230.501"),
    }
    lean_sections = {
        "/us/cfr/t17/s230.500": _lean(
            "230.500", subdivisions=[("a", "inForce"), ("c", "reserved")]
        ),
        "/us/cfr/t17/s230.501": _lean("230.501", subdivisions=[("a", "inForce")]),
    }
    return crosswalk.build_crosswalk(
        lex_sections,
        lean_sections,
        corpus_digest="test-corpus-digest",
        lean_source_files=("UsLaw/Cfr/T17/S0.lean",),
    )


def _write_cli_inputs(tmp_path):
    lexcore_root = tmp_path / "lexcore"
    corpus_dir = lexcore_root / "corpus"
    (corpus_dir / "ecfr").mkdir(parents=True)
    manifest = {
        "corpus_digest": "cli-test-digest",
        "docs": [
            {
                "source": "ecfr",
                "doc": "17 CFR 230.500",
                "path": "ecfr/17-CFR-230.500.jsonl",
                "as_of": "2024-01-01",
            }
        ],
    }
    (corpus_dir / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    rows = [
        {"id": "ecfr:17-CFR-230.500", "path": ["230.500"], "kind": "rule"},
        {"id": "ecfr:17-CFR-230.500(a)", "path": ["230.500", "(a)"], "kind": "rule"},
    ]
    corpus_file = corpus_dir / "ecfr/17-CFR-230.500.jsonl"
    corpus_file.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")

    lean_root = tmp_path / "lean-us-law"
    title_dir = lean_root / "UsLaw/Cfr/T17"
    title_dir.mkdir(parents=True)
    (title_dir / "S0.lean").write_text(
        'noncomputable def «s230.500» : Sec := ⟨"/us/cfr/t17/s230.500", '
        '.inForce, [("a", .inForce)]⟩\n',
        encoding="utf-8",
    )
    return lexcore_root, lean_root


def test_parse_lean_sections_reads_status_and_subdivision_status():
    text = (
        'noncomputable def «s230.500» : Sec := ⟨"/us/cfr/t17/s230.500", '
        '.inForce, [("a", .inForce), ("a/1", .reserved)]⟩\n'
        'noncomputable def «s40.1» : Sec := ⟨"/us/cfr/t17/s40.1", .reserved, []⟩\n'
    )
    sections = crosswalk.parse_lean_sections(text, "S0.lean")
    by_id = {section.canonical_id: section for section in sections}

    assert by_id["/us/cfr/t17/s230.500"].status == "inForce"
    assert by_id["/us/cfr/t17/s230.500"].subdivisions == (
        ("a", "inForce"),
        ("a/1", "reserved"),
    )
    assert by_id["/us/cfr/t17/s40.1"].status == "reserved"
    assert by_id["/us/cfr/t17/s40.1"].subdivisions == ()


def test_parse_lean_sections_rejects_unparsed_definitions():
    text = 'noncomputable def bad : Sec := ⟨"/us/cfr/t17/s230.500", .inForce, []⟩\n'

    with pytest.raises(ValueError, match=r"parsed 0 of 1 Sec definitions"):
        crosswalk.parse_lean_sections(text, "S0.lean")


def test_load_lexcore_uses_manifest_path_and_normalizes_parentheses(tmp_path):
    corpus_dir = tmp_path / "corpus"
    (corpus_dir / "ecfr").mkdir(parents=True)
    manifest = {
        "corpus_digest": "test-digest",
        "docs": [
            {
                "source": "ecfr",
                "doc": "17 CFR 275.206(4)-1",
                "path": "ecfr/17-CFR-275.206-4-1.jsonl",
                "as_of": "2022-04-15",
            }
        ],
    }
    (corpus_dir / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    rows = [
        {
            "id": "ecfr:17-CFR-275.206(4)-1",
            "path": ["275.206(4)-1"],
            "kind": "rule",
        },
        {
            "id": "ecfr:17-CFR-275.206(4)-1(a)(1)",
            "path": ["275.206(4)-1", "(a)", "(1)"],
            "kind": "rule",
        },
    ]
    (corpus_dir / "ecfr/17-CFR-275.206-4-1.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8"
    )

    sections, digest = crosswalk.load_lexcore(corpus_dir)

    assert digest == "test-digest"
    assert set(sections) == {"275.206(4)-1"}
    assert set(sections["275.206(4)-1"].provisions) == {"", "a/1"}
    assert sections["275.206(4)-1"].provisions["a/1"].id == ("ecfr:17-CFR-275.206(4)-1(a)(1)")


def test_build_crosswalk_classifies_matches_annotations_and_structural_differences():
    result = _fixture_crosswalk()

    assert result.summary["sections"] == 2
    assert result.summary["shared_section_ids"] == 2
    assert result.summary["lexcore_identifiers"] == 7
    assert result.summary["lean_us_law_identifiers"] == 5
    assert result.summary["matched_identifiers"] == 4
    assert result.summary["lexcore_only_annotations"] == 2
    assert result.summary["lexcore_only_structural"] == 1
    assert result.summary["lean_us_law_only"] == 1
    assert result.summary["sections_identical"] == 1
    assert result.summary["sections_with_annotation_only_extras"] == 0
    assert result.summary["sections_with_structural_divergence"] == 1
    assert result.summary["annotation_kinds"] == {"definition": 1, "note": 1}
    assert result.summary["matched_lean_us_law_statuses"] == {"inForce": 4}

    first = result.sections[0]
    rows = {row.subdivision_path: row for row in first.rows}
    assert rows[""].result == crosswalk.MATCH
    assert rows["a"].result == crosswalk.MATCH
    assert rows["a/note"].result == crosswalk.LEXCORE_ONLY_ANNOTATION
    assert rows["a/note"].annotation_kind == "note"
    assert rows["def:emergency"].annotation_kind == "definition"
    assert rows["b"].result == crosswalk.LEXCORE_ONLY_STRUCTURAL
    assert rows["c"].result == crosswalk.LEAN_US_LAW_ONLY
    assert rows["c"].lean_us_law_status == "reserved"
    assert rows["a"].lexcore_id == "ecfr:17-CFR-230.500[a]"
    assert rows["a"].lean_us_law_id == "/us/cfr/t17/s230.500"


def test_crosswalk_json_marks_hash_unavailable_for_every_entry():
    data = crosswalk.crosswalk_json(_fixture_crosswalk())

    assert data["schema"] == "lexcore-lean-us-law-crosswalk/1"
    assert data["sources"]["source_hashes"] == "not available from lean-us-law"
    assert data["sources"]["lean_us_law"]["commit"] == crosswalk.LEAN_US_LAW_COMMIT
    assert data["sources"]["lexcore"]["corpus_digest"] == "test-corpus-digest"
    assert len(data["sections"]) == 2
    for section in data["sections"]:
        assert section["source_hash"] == "not available from lean-us-law"
        assert section["counts"]["matched_identifiers"] >= 1
        assert section["entries"]
        for entry in section["entries"]:
            assert entry["source_hash"] == "not available from lean-us-law"
            assert "result" in entry
            assert "subdivision_path" in entry
    json.dumps(data)


def test_markdown_report_lists_matches_divergences_and_hash_gap():
    report = crosswalk.render_markdown(_fixture_crosswalk())

    assert "# lean-us-law identifier crosswalk" in report
    assert "**Source hashes:** **not available from lean-us-law** for every entry." in report
    assert "`230.500`" in report
    assert "`230.501`" in report
    assert "## Structural divergences" in report
    assert "### 230.500" in report
    assert "lexcore-only structural paths: `b`." in report
    assert "lean-us-law-only paths: `c`." in report
    assert "| `230.500` | 1 | 0 | 1 | 2 |" in report
    assert "not available from lean-us-law |" in report


def test_cli_writes_markdown_and_json(tmp_path, monkeypatch):
    lexcore_root, lean_root = _write_cli_inputs(tmp_path)
    report = tmp_path / "report.md"
    json_report = tmp_path / "report.json"
    monkeypatch.setattr(crosswalk, "REPO_ROOT", lexcore_root)

    exit_code = crosswalk.main(
        [
            "--lean-us-law",
            str(lean_root),
            "--report",
            str(report),
            "--json-report",
            str(json_report),
        ]
    )

    assert exit_code == 0
    assert "`230.500`" in report.read_text(encoding="utf-8")
    data = json.loads(json_report.read_text(encoding="utf-8"))
    assert data["summary"]["matched_identifiers"] == 2
    assert data["sections"][0]["entries"][0]["source_hash"] == ("not available from lean-us-law")
