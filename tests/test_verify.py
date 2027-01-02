import hashlib
import json
import shutil

import pytest

from lexcore.ingest.manifest import (
    LEGACY_SCHEMAS,
    SCHEMA,
    build_manifest,
    corpus_digest,
    load_manifest,
    write_manifest,
)
from lexcore.verify import verify

from .conftest import CORPUS


@pytest.fixture
def corpus_copy(tmp_path):
    dst = tmp_path / "corpus"
    shutil.copytree(CORPUS, dst)
    return dst


def test_committed_corpus_verifies():
    rep = verify(CORPUS)
    assert rep.ok, rep.errors
    assert rep.docs == len(load_manifest(CORPUS)["docs"]) and rep.provisions > 4000


def test_manifest_is_current_and_carries_licences():
    m = load_manifest(CORPUS)
    assert m["schema"] == SCHEMA
    assert json.loads((CORPUS / "MANIFEST.json").read_text()) == build_manifest(CORPUS)
    for d in m["docs"]:
        assert d["licence"] and d["attribution"] and "store_text" in d
        assert "as_of" in d and "checked_at" in d


def test_tampered_text_is_caught(corpus_copy):
    f = corpus_copy / "legislation-uk" / "ukpga-2000-8-section-21.jsonl"
    lines = f.read_text(encoding="utf-8").splitlines()
    p = json.loads(lines[1])
    p["text"] = p["text"].replace("must not", "may")
    lines[1] = json.dumps(p, ensure_ascii=False)
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rep = verify(corpus_copy)
    assert not rep.ok
    assert any("section/21(1): sha256" in e for e in rep.errors)


def test_withheld_text_must_stay_withheld(corpus_copy):
    f = corpus_copy / "ecfr" / "17-CFR-230.503.jsonl"
    lines = f.read_text(encoding="utf-8").splitlines()
    i = next(i for i, ln in enumerate(lines) if json.loads(ln)["text"])
    p = json.loads(lines[i])
    p["store_text"] = False  # licence says: do not redistribute, but the text is still there
    lines[i] = json.dumps(p, ensure_ascii=False)
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rep = verify(corpus_copy)
    assert any("store_text is false but text is present" in e for e in rep.errors)


def test_unlisted_file_and_stale_manifest(corpus_copy):
    shutil.copy(corpus_copy / "ecfr" / "17-CFR-230.503.jsonl", corpus_copy / "ecfr" / "extra.jsonl")
    rep = verify(corpus_copy)
    assert any("not in the manifest" in e for e in rep.errors)


def test_legacy_schema_is_read(corpus_copy):
    path = corpus_copy / "MANIFEST.json"
    data = json.loads(path.read_text())
    data["schema"] = LEGACY_SCHEMAS[0]
    for d in data["docs"]:
        del d["checked_at"]
    path.write_text(json.dumps(data))
    m = load_manifest(corpus_copy)
    assert all(d["checked_at"] is None for d in m["docs"])
    assert build_manifest(corpus_copy)["schema"] == SCHEMA


def test_checked_at_survives_a_rebuild(corpus_copy):
    path = corpus_copy / "MANIFEST.json"
    data = json.loads(path.read_text())
    data["docs"][0]["checked_at"] = "2026-12-01"
    path.write_text(json.dumps(data))
    assert build_manifest(corpus_copy)["docs"][0]["checked_at"] == "2026-12-01"
    assert verify(corpus_copy).ok


def test_corpus_digest_has_the_documented_form():
    # By hand, from SEMANTICS.md: sorted "<path> <content_digest>" lines, no newline at the end.
    docs = [
        {"path": "b/2.jsonl", "content_digest": "22"},
        {"path": "a/1.jsonl", "content_digest": "11"},
    ]
    expected = hashlib.sha256(b"a/1.jsonl 11\nb/2.jsonl 22").hexdigest()
    assert corpus_digest(docs) == corpus_digest(docs[::-1]) == expected


@pytest.mark.parametrize("digest", [None, "", "0" * 64])
def test_wrong_or_missing_corpus_digest_is_caught(corpus_copy, digest):
    path = corpus_copy / "MANIFEST.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if digest is None:
        del data["corpus_digest"]
    else:
        data["corpus_digest"] = digest
    path.write_text(json.dumps(data), encoding="utf-8")
    rep = verify(corpus_copy)
    assert len(rep.errors) == 1 and "corpus_digest" in rep.errors[0]


def test_corpus_digest_follows_the_text_and_not_the_drift_date(corpus_copy):
    before = load_manifest(corpus_copy)["corpus_digest"]
    path = corpus_copy / "MANIFEST.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["docs"][0]["checked_at"] = "2027-01-01"
    path.write_text(json.dumps(data), encoding="utf-8")
    write_manifest(corpus_copy)
    assert load_manifest(corpus_copy)["corpus_digest"] == before
    (corpus_copy / data["docs"][0]["path"]).unlink()
    write_manifest(corpus_copy)
    assert load_manifest(corpus_copy)["corpus_digest"] != before


def test_legacy_manifest_may_lack_the_corpus_digest(corpus_copy):
    path = corpus_copy / "MANIFEST.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["schema"] = LEGACY_SCHEMAS[0]
    del data["corpus_digest"]
    path.write_text(json.dumps(data), encoding="utf-8")
    assert verify(corpus_copy).ok


@pytest.mark.parametrize("bad", [b'{"id": "x"', b"[]", b'{"id": "\xe2\x80'])
def test_malformed_line_is_reported_and_other_documents_are_checked(corpus_copy, bad):
    f = corpus_copy / "legislation-uk" / "ukpga-2000-8-section-21.jsonl"
    lineno = len(f.read_bytes().splitlines()) + 1
    with f.open("ab") as fh:
        fh.write(bad + b"\n")
    other = corpus_copy / "ecfr" / "17-CFR-230.503.jsonl"
    other.write_bytes(other.read_bytes() + b"{\n")
    rep = verify(corpus_copy)
    assert not rep.ok
    assert len(rep.errors) == 2
    assert any(f"{f.name}:{lineno}: invalid JSON" in e for e in rep.errors)
    assert any(other.name in e for e in rep.errors)
    assert rep.docs == len(load_manifest(corpus_copy)["docs"])


S21 = "legislation-uk/ukpga-2000-8-section-21.jsonl"
S21_2 = "legislation-uk:ukpga/2000/8/section/21(2)"  # 37 characters, marker over all of them


def _edit_row(corpus, rel, pid, change):
    f = corpus / rel
    lines = f.read_text(encoding="utf-8").splitlines()
    i = next(i for i, ln in enumerate(lines) if json.loads(ln)["id"] == pid)
    p = json.loads(lines[i])
    change(p)
    lines[i] = json.dumps(p, ensure_ascii=False)
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_committed_markers_have_checked_spans():
    p = next(
        json.loads(ln)
        for ln in (CORPUS / S21).read_text(encoding="utf-8").splitlines()
        if json.loads(ln)["id"] == S21_2
    )
    m = p["exception_markers"][0]
    assert m["span"] == [0, len(p["text"])] == [0, 37] and m["text"] == p["text"]


@pytest.mark.parametrize(
    "span, text, error",
    [
        (None, "", "is not a pair of integer offsets"),
        ([37, 0], "", "is not 0 <= start < end"),
        ([5, 5], "", "is not 0 <= start < end"),
        ([87, 127], "", "ends past the end of the text (37 characters)"),
        ([0, 38], "But subsection (1) does not apply if—", "ends past the end of the text"),
        ([-37, 37], "But subsection (1) does not apply if—", "is not 0 <= start < end"),
        ([False, True], "B", "is not a pair of integer offsets"),
        ([0.0, 3.0], "But", "is not a pair of integer offsets"),
        ([0, 3, 5], "But", "is not a pair of integer offsets"),
        ("0-3", "But", "is not a pair of integer offsets"),
        ([0, 3], "", "marker has no text"),
        ([0, 3], "Bu", "span text mismatch"),
    ],
)
def test_bad_marker_span_is_caught(corpus_copy, span, text, error):
    # Marker span and text feed neither the manifest counts nor the content digest, so each of
    # these edits leaves the manifest current: only the span check can catch it.
    def change(p):
        p["exception_markers"][0].update(span=span, text=text)

    p = _edit_row(corpus_copy, S21, S21_2, change)
    rep = verify(corpus_copy)
    where = f"{S21_2}#{p['exception_markers'][0]['marker_id']}: "
    assert [e for e in rep.errors if e.startswith(where)], rep.errors
    assert any(error in e for e in rep.errors), rep.errors
    assert len(rep.errors) == 1, rep.errors


def test_marker_may_start_later_in_the_text(corpus_copy):
    def change(p):
        p["exception_markers"][0].update(span=[4, 18], text="subsection (1)")

    _edit_row(corpus_copy, S21, S21_2, change)
    assert verify(corpus_copy).ok


@pytest.mark.parametrize("span, ok", [([0, 37], True), (None, False), ([9, 3], False)])
def test_marker_span_is_checked_when_text_is_withheld(corpus_copy, span, ok):
    def change(p):
        p.update(store_text=False, text="")
        p["exception_markers"][0].update(span=span, text="")

    p = _edit_row(corpus_copy, S21, S21_2, change)
    where = f"{S21_2}#{p['exception_markers'][0]['marker_id']}: span"
    errors = [e for e in verify(corpus_copy).errors if e.startswith(where)]
    assert (errors == []) is ok, errors
