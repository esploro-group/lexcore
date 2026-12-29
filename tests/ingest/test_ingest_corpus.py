"""Corpus files: SPEC conformance, deterministic writing, re-ingestion diff, manifest, eval."""

import json
from pathlib import Path

import pytest

lxml = pytest.importorskip("lxml")  # the source parsers need the ingest extra

from lexcore.hashing import EMPTY_SHA256, child_ids, derived_hashes  # noqa: E402
from lexcore.ingest import read_corpus, sha256_text, write_corpus  # noqa: E402
from lexcore.ingest.core import (  # noqa: E402
    DOC_FIELDS,
    FIELD_ORDER,
    PROVISION_KINDS,
    ROW_FLAGS,
    finalize,
)
from lexcore.ingest.diff import diff_provisions  # noqa: E402
from lexcore.ingest.diff import main as diff_main  # noqa: E402
from lexcore.ingest.eval import SPLITS, evaluate, load_labels, predictions  # noqa: E402
from lexcore.ingest.manifest import build_manifest  # noqa: E402
from lexcore.ingest.markers import MARKER_KINDS, detect_markers  # noqa: E402
from lexcore.ingest.migrate import load_context, migration  # noqa: E402
from lexcore.ingest.sources import ecfr  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "corpus"
RAW = Path(__file__).parent / "fixtures" / "raw"
LABELS = Path(__file__).parent / "fixtures" / "labels.jsonl"
MIGRATION = Path(__file__).parent / "fixtures" / "marker_migration.json"
FILES = sorted(CORPUS.glob("*/*.jsonl"))


@pytest.mark.parametrize("path", FILES, ids=[p.name for p in FILES])
def test_committed_corpus_conforms_to_spec(path):
    provs = read_corpus(path)
    assert provs
    ids = [p["id"] for p in provs]
    assert len(ids) == len(set(ids))
    kids = child_ids((p["id"], p["path"]) for p in provs)
    derived = derived_hashes(provs)
    for p in provs:
        assert tuple(k for k in p if k not in DOC_FIELDS + ROW_FLAGS) == FIELD_ORDER
        assert tuple(p)[: len(FIELD_ORDER)] == FIELD_ORDER
        assert all(p[k] is True for k in ROW_FLAGS if k in p)  # flags are written only when true
        assert p["id"].startswith(p["source"].split("-")[0])
        assert p["kind"] in PROVISION_KINDS
        if p.get("container"):
            assert p["text"] == "" and kids[p["id"]]
            assert p["sha256"] == derived[p["id"]] != EMPTY_SHA256
            assert all(m["span"] is None and m["text"] == "" for m in p["exception_markers"])
            continue
        if p["store_text"]:
            assert p["sha256"] == sha256_text(p["text"])
            assert p["sha256"] != EMPTY_SHA256, f"{p['id']}: empty text, not marked container"
        mids = [m["marker_id"] for m in p["exception_markers"]]
        assert len(mids) == len(set(mids))
        for m in p["exception_markers"]:
            assert m["kind"] in MARKER_KINDS
            a, b = m["span"]
            assert 0 <= a <= b <= len(p["text"])
            if p["store_text"]:
                assert p["text"][a:b] == m["text"]


def test_manifest_matches_corpus():
    on_disk = json.loads((CORPUS / "MANIFEST.json").read_text())
    assert on_disk == build_manifest(CORPUS)


def section(tmp_path):
    return ecfr.parse_section_xml(
        (RAW / "ecfr-240.15l-1.xml").read_bytes(),
        "17",
        "2019-09-10",
        retrieved_at="2026-01-01T00:00:00Z",
    )


def test_reingesting_unchanged_text_is_byte_identical(tmp_path):
    out = tmp_path / "x.jsonl"
    write_corpus(section(tmp_path), out)
    first = out.read_bytes()
    again = ecfr.parse_section_xml(
        (RAW / "ecfr-240.15l-1.xml").read_bytes(),
        "17",
        "2019-09-10",
        retrieved_at="2026-12-14T09:99:00Z",
    )
    write_corpus(again, out)
    assert out.read_bytes() == first  # retrieved_at of unchanged provisions is preserved


@pytest.mark.parametrize("xml", sorted(RAW.glob("ecfr-*.xml")), ids=lambda p: p.stem)
def test_ecfr_fixture_ids_match_pinned_corpus(xml):
    section = xml.stem.removeprefix("ecfr-")
    pinned = read_corpus(CORPUS / "ecfr" / f"17-CFR-{section}.jsonl")
    parsed = ecfr.parse_section_xml(xml.read_bytes(), "17", pinned[0]["as_of"])
    assert [row["id"] for row in parsed] == [row["id"] for row in pinned]


def test_ids_stable_across_reingestion():
    a = ecfr.parse_section_xml((RAW / "ecfr-240.15l-1.xml").read_bytes(), "17", "x")
    b = ecfr.parse_section_xml((RAW / "ecfr-240.15l-1.xml").read_bytes(), "17", "y")
    assert [p["id"] for p in a] == [p["id"] for p in b]
    assert [m["marker_id"] for p in a for m in p["exception_markers"]] == [
        m["marker_id"] for p in b for m in p["exception_markers"]
    ]


def test_diff_reports_text_and_marker_changes(tmp_path):
    old = section(tmp_path)
    new = json.loads(json.dumps(old))
    by = {p["id"]: p for p in new}
    changed = by["ecfr:17-CFR-240.15l-1(a)(1)"]
    changed["text"] += " This paragraph does not apply to a bank."
    changed["sha256"] = sha256_text(changed["text"])
    changed["exception_markers"] = detect_markers(changed["text"], provision_id=changed["id"])
    new.remove(by["ecfr:17-CFR-240.15l-1(b)(3)"])
    d = diff_provisions(old, new)
    assert [x["id"] for x in d["changed"]] == ["ecfr:17-CFR-240.15l-1(a)(1)"]
    assert [x["id"] for x in d["removed"]] == ["ecfr:17-CFR-240.15l-1(b)(3)"]
    assert d["markers"][0]["added"] and not d["added"]
    write_corpus(old, tmp_path / "old.jsonl")
    write_corpus(new, tmp_path / "new.jsonl")
    assert diff_main([str(tmp_path / "old.jsonl"), str(tmp_path / "new.jsonl")]) == 1
    assert diff_main([str(tmp_path / "old.jsonl"), str(tmp_path / "old.jsonl")]) == 0


def test_labels_are_well_formed():
    labels = load_labels(LABELS)
    assert len(labels) >= 600
    assert len({x["id"] for x in labels}) == len(labels)
    assert {x["source"] for x in labels} >= {"ecfr", "legislation-uk", "eurlex"}
    assert {x["split"] for x in labels} <= set(SPLITS) - {"all"}
    current = {p["id"]: p["sha256"] for f in FILES for p in read_corpus(f)}
    for lab in labels:
        assert current.get(lab["id"]) == lab["sha256"], lab["id"]  # labels track corpus text
        for g in lab["carve_outs"]:
            assert lab["text"][g["span"][0] : g["span"][1]] == g["anchor"]
            assert g["kind"] in MARKER_KINDS


@pytest.fixture(scope="module")
def scored():
    labels = load_labels(LABELS)
    preds = predictions(labels, CORPUS)

    def score(*splits):
        return evaluate([x for x in labels if not splits or x["split"] in splits], preds)

    return score


def test_detector_on_tuning_splits(scored):
    """Everything the detector has been tuned on (incl. held-out samples A and B after scoring)."""
    res = scored("dev", "tune", "heldout_v1", "heldout_a", "heldout_b")
    assert res["recall"] >= 0.98, res["misses"]
    assert res["precision"] >= 0.92, res["false_positives"]


def test_detector_on_heldout(scored):
    """Sample C, labelled blind after detector v2.2 was frozen; measured recall 0.945 [0.867,
    0.978], precision 0.943. A regression floor, not a target: do not tune on these misses without
    drawing a fresh held-out sample (see draw_sample.py)."""
    res = scored("heldout")
    assert res["gold_units"] >= 60
    assert res["recall"] >= 0.94, res["misses"]
    assert res["precision"] >= 0.90, res["false_positives"]


def test_detector_context_covers_corpus():
    saved = load_context()
    for f in FILES:
        for p in read_corpus(f):
            assert saved[p["id"]]["sha256"] == p["sha256"], p["id"]


def test_committed_migration_report_is_current():
    committed = json.loads(MIGRATION.read_text(encoding="utf-8"))
    fresh = migration(CORPUS, None)
    assert committed["docs"] == fresh["docs"]
    assert committed["totals"] == fresh["totals"]


def test_finalize_flags_containers_and_derives_their_hash():
    """#100: a row with no text but with children is a container; its hash is derived from its
    children, a change to a grandchild moves it, and its heading marker covers it whole."""
    from lexcore.ingest.core import DocMeta, Draft

    def mk(i, path, text, heading="Exemption for overseas communications"):
        return Draft(i, path, "rule", heading, text, "u", headings=[heading])

    def drafts(point_text):
        return [
            mk("t:art1", ["art1"], ""),
            mk("t:art1(1)", ["art1", "(1)"], ""),
            mk("t:art1(1)(a)", ["art1", "(1)", "(a)"], point_text),
            mk("t:art1(2)", ["art1", "(2)"], "Second paragraph."),
            mk("t:art2", ["art2"], "Leaf article with text.", heading="Scope"),
        ]

    meta = DocMeta(source="t", doc="T", as_of="2026-01-01", retrieved_at="x", licence="l")
    a = {p["id"]: p for p in finalize(drafts("First point."), meta)}
    b = {p["id"]: p for p in finalize(drafts("First point, amended."), meta)}
    assert a["t:art1"]["container"] and a["t:art1(1)"]["container"]
    assert "container" not in a["t:art2"] and "container" not in a["t:art1(2)"]
    for p in a.values():
        assert p["sha256"] != EMPTY_SHA256
    assert a["t:art1"]["sha256"] == derived_hashes(list(a.values()))["t:art1"]
    # a grandchild's text change moves the nested container and the article; siblings stay
    assert a["t:art1(1)"]["sha256"] != b["t:art1(1)"]["sha256"]
    assert a["t:art1"]["sha256"] != b["t:art1"]["sha256"]
    assert a["t:art1(2)"]["sha256"] == b["t:art1(2)"]["sha256"]
    assert a["t:art2"]["sha256"] == b["t:art2"]["sha256"]
    # the heading's exemption marker sits on the article, whole, not as a zero-width span
    (m,) = a["t:art1"]["exception_markers"]
    assert m["kind"] == "exemption" and m["span"] is None and m["text"] == ""


def test_finalize_withheld_text_still_derives_container_hashes():
    from lexcore.ingest.core import DocMeta, Draft

    d = [
        Draft(id="t:s1", path=["s1"], kind="rule", heading="h", text="", source_url="u"),
        Draft(
            id="t:s1(a)", path=["s1", "(a)"], kind="rule", heading="h", text="A.", source_url="u"
        ),
    ]
    meta = DocMeta(
        source="t", doc="T", as_of="2026-01-01", retrieved_at="x", licence="l", store_text=False
    )
    out = finalize(d, meta)
    assert out[0]["container"] and out[0]["sha256"] == derived_hashes(out)["t:s1"]
    assert out[1]["text"] == "" and out[1]["sha256"] == sha256_text("A.")
