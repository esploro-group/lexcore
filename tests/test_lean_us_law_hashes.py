"""Tests for the lean-us-law follow-up eCFR hash comparison."""

from __future__ import annotations

import importlib.util
import json
import sys

from .conftest import REPO

_SPEC = importlib.util.spec_from_file_location(
    "lean_us_law_hashes", REPO / "scripts/lean_us_law_hashes.py"
)
assert _SPEC is not None and _SPEC.loader is not None
hash_report = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = hash_report
_SPEC.loader.exec_module(hash_report)


def _prov(ident: str, digest: str, *, container: bool = False, text_length: int = 0):
    return hash_report.SnapshotProvision(
        id=ident, sha256=digest, container=container, text_length=text_length
    )


def _entry():
    return {
        "section": "40.11",
        "lexcore_document": "17 CFR 40.11",
        "lexcore_as_of": "2026-12-09",
    }


def _crosswalk():
    return {
        "schema": "lexcore-lean-us-law-crosswalk/1",
        "sources": {
            "lexcore": {"corpus_digest": "test-corpus-digest"},
            "lean_us_law": {
                "repository": "https://github.com/lexifina/lean-us-law",
                "commit": "test-commit",
                "ecfr_edition": "2026-12-03",
            },
        },
        "sections": [_entry()],
    }


def _snapshots():
    pinned = {
        "": _prov("ecfr:17-CFR-40.11", "root-pin", text_length=60),
        "a": _prov("ecfr:17-CFR-40.11(a)", "child-a"),
        "b": _prov("ecfr:17-CFR-40.11(b)", "child-b"),
    }
    as_of = dict(pinned)
    edition = {
        "": _prov("ecfr:17-CFR-40.11", "root-old-edition", container=True),
        "a": _prov("ecfr:17-CFR-40.11(a)", "child-a"),
        "b": _prov("ecfr:17-CFR-40.11(b)", "child-b"),
    }
    return pinned, as_of, edition


def _comparison():
    pinned, as_of, edition = _snapshots()
    return hash_report.build_hash_comparison(
        _crosswalk(),
        {"40.11": pinned},
        {"40.11": as_of},
        {"40.11": edition},
    )


def test_normalized_path_removes_parentheses_per_segment():
    assert hash_report.normalized_path(["40.11", "(a)", "(1)", "(i)"]) == "a/1/i"
    assert hash_report.normalized_path(["230.144", "preliminary-note"]) == "preliminary-note"


def test_compare_section_reports_same_date_and_edition_differences():
    pinned, as_of, edition = _snapshots()
    section = hash_report.compare_section(
        _entry(), pinned, as_of, edition, edition_date="2026-12-03"
    )

    assert section.counts["pinned_identifiers"] == 3
    assert section.counts["ecfr_at_lexcore_as_of_identifiers"] == 3
    assert section.counts["ecfr_at_edition_identifiers"] == 3
    assert section.counts["same_date_same_text"] == 3
    assert section.counts["same_date_different_text"] == 0
    assert section.counts["same_text_at_both_dates"] == 2
    assert section.counts["different_edition"] == 1
    rows = {row.subdivision_path: row for row in section.rows}
    assert rows[""].same_date_status == hash_report.SAME_DATE_SAME_TEXT
    assert rows[""].edition_status == hash_report.DIFFERENT_EDITION
    assert rows["a"].edition_status == hash_report.SAME_TEXT_AT_BOTH_DATES
    assert section.urls["edition"] == (
        "https://www.ecfr.gov/api/versioner/v1/full/2026-12-03/title-17.xml?section=40.11"
    )


def test_compare_section_separates_same_date_different_text():
    pinned, as_of, edition = _snapshots()
    as_of["a"] = _prov("ecfr:17-CFR-40.11(a)", "different-at-same-date")
    section = hash_report.compare_section(
        _entry(), pinned, as_of, edition, edition_date="2026-12-03"
    )

    assert section.counts["same_date_same_text"] == 2
    assert section.counts["same_date_different_text"] == 1
    rows = {row.subdivision_path: row for row in section.rows}
    assert rows["a"].same_date_status == hash_report.SAME_DATE_DIFFERENT_TEXT


def test_compare_section_reports_path_coverage_differences():
    pinned = {"": _prov("root", "root"), "a": _prov("a", "a")}
    as_of = {"": _prov("root", "root"), "a": _prov("a", "a"), "b": _prov("b", "b")}
    edition = {"": _prov("root", "root"), "c": _prov("c", "c")}
    section = hash_report.compare_section(
        _entry(), pinned, as_of, edition, edition_date="2026-12-03"
    )

    assert section.counts["same_date_same_text"] == 2
    assert section.counts["as_of_missing_pinned_paths"] == 0
    assert section.counts["as_of_extra_paths"] == 1
    assert section.counts["edition_missing_paths"] == 2
    assert section.counts["edition_extra_paths"] == 1
    rows = {row.subdivision_path: row for row in section.rows}
    assert rows["b"].same_date_status == hash_report.ONLY_IN_ECFR_AT_AS_OF
    assert rows["b"].edition_status == hash_report.ONLY_IN_AS_OF_XML
    assert rows["c"].edition_status == hash_report.ONLY_IN_EDITION_XML


def test_build_hash_comparison_summarizes_sections():
    comparison = _comparison()

    assert comparison.corpus_digest == "test-corpus-digest"
    assert comparison.lean_us_law_commit == "test-commit"
    assert comparison.edition_date == "2026-12-03"
    assert comparison.summary["sections"] == 1
    assert comparison.summary["pinned_identifiers"] == 3
    assert comparison.summary["same_date_different_text"] == 0
    assert comparison.summary["different_edition"] == 1
    assert comparison.summary["sections_with_different_edition"] == 1
    assert comparison.summary["sections_with_same_date_different_text"] == 0
    assert comparison.summary["sections_with_path_set_differences"] == 0


def test_hashes_json_contains_every_row_and_unavailable_lean_hash_marker():
    data = hash_report.hashes_json(_comparison())

    assert data["schema"] == "lexcore-lean-us-law-ecfr-hashes/1"
    assert data["sources"]["lean_us_law"]["source_hash"] == "not available from lean-us-law"
    assert data["summary"]["different_edition"] == 1
    section = data["sections"][0]
    assert section["urls"]["as_of"].endswith("?section=40.11")
    rows = {row["subdivision_path"]: row for row in section["rows"]}
    assert rows[""]["pinned_sha256"] == "root-pin"
    assert rows[""]["ecfr_at_lexcore_as_of_sha256"] == "root-pin"
    assert rows[""]["ecfr_at_lean_us_law_edition_sha256"] == "root-old-edition"
    assert rows[""]["lexcore_id"] == "ecfr:17-CFR-40.11"
    assert rows[""]["edition_status"] == "different edition"


def test_markdown_report_separates_same_date_and_edition_findings():
    report = hash_report.render_markdown(_comparison())

    assert "**Same date:** 3 of 3 pinned hashes reproduce" in report
    assert "**0 same date, different text**" in report
    assert "**1 different edition** in 1 section." in report
    assert "not available from lean-us-law" in report
    assert "## Same date, different text" in report
    assert "## Different edition" in report
    assert "lexcore's `as_of` (2026-12-09) is later than lean-us-law's edition date" in report
    assert "container=False, 60 own-text characters" in report
    assert "container=True, 0 own-text characters" in report
    assert "All 2 other hashes in the section match at both dates." in report
    assert "40.11" in report


def test_fetch_xml_uses_cached_file_without_network(tmp_path):
    cache_file = tmp_path / "40.11" / "2026-12-03.xml"
    cache_file.parent.mkdir(parents=True)
    cache_file.write_bytes(b"<DIV8>cached</DIV8>")

    result = hash_report.fetch_xml(None, "40.11", "2026-12-03", tmp_path)

    assert result == b"<DIV8>cached</DIV8>"


def test_fetch_xml_caches_official_response(tmp_path, monkeypatch):
    class Response:
        status_code = 200
        content = b"<DIV8>fresh</DIV8>"

    class Client:
        url = ""

        def get(self, url):
            self.url = url
            return Response()

    client = Client()
    monkeypatch.setattr(hash_report.time, "sleep", lambda _: None)

    result = hash_report.fetch_xml(client, "40.11", "2026-12-03", tmp_path)

    assert result == b"<DIV8>fresh</DIV8>"
    assert client.url.endswith("/2026-12-03/title-17.xml?section=40.11")
    assert (tmp_path / "40.11" / "2026-12-03.xml").read_bytes() == result


def test_cli_writes_markdown_and_json_without_network(tmp_path, monkeypatch):
    pinned, as_of, edition = _snapshots()
    crosswalk_path = tmp_path / "crosswalk.json"
    crosswalk_path.write_text(json.dumps(_crosswalk()), encoding="utf-8")
    report = tmp_path / "report.md"
    json_report = tmp_path / "report.json"
    monkeypatch.setattr(hash_report, "load_pinned", lambda corpus, ids: {"40.11": pinned})
    monkeypatch.setattr(
        hash_report,
        "collect_snapshots",
        lambda crosswalk, cache_dir: ({"40.11": as_of}, {"40.11": edition}),
    )
    monkeypatch.setattr(hash_report, "REPO_ROOT", tmp_path)

    exit_code = hash_report.main(
        [
            "--crosswalk",
            str(crosswalk_path),
            "--report",
            str(report),
            "--json-report",
            str(json_report),
            "--cache-dir",
            str(tmp_path / "cache"),
        ]
    )

    assert exit_code == 0
    assert "**1 different edition** in 1 section." in report.read_text(encoding="utf-8")
    data = json.loads(json_report.read_text(encoding="utf-8"))
    assert data["summary"]["pinned_identifiers"] == 3
    assert data["sections"][0]["counts"]["different_edition"] == 1
