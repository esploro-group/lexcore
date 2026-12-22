"""Container provisions (#100): rows with no text of their own carry a hash derived from their
children, never sha256(""), so a pin on one moves when any of its paragraphs changes."""

import json
import shutil

import pytest

from lexcore import drift, registry
from lexcore.cli import main
from lexcore.corpus import Corpus, read_jsonl
from lexcore.hashing import (
    EMPTY_SHA256,
    child_ids,
    container_sha256,
    derived_hashes,
    sha256_hex,
    text_sha256,
)
from lexcore.ingest.core import mark_containers, read_corpus, write_corpus
from lexcore.ingest.manifest import write_manifest
from lexcore.verify import verify

from .conftest import CORPUS, REPO

ART12 = "eurlex:32024R1689:art12"
AI_ACT = "eurlex/32024R1689.jsonl"


def _rows():
    for f in sorted(CORPUS.glob("*/*.jsonl")):
        yield f, read_corpus(f)


def test_no_stored_row_has_the_empty_string_hash():
    containers = 0
    for f, rows in _rows():
        kids = child_ids((r["id"], r["path"]) for r in rows)
        for r in rows:
            assert r["sha256"] != EMPTY_SHA256, f"{f.name}: {r['id']} pins sha256('')"
            if r.get("store_text", True) and not r["text"]:
                assert r.get("container") is True, f"{r['id']}: empty text, not a container"
            if r.get("container"):
                containers += 1
                assert r["text"] == "" and kids[r["id"]]
    assert containers >= 650  # every row that used to carry sha256("") (issue #100)


def test_container_hashes_are_distinct_and_derived_from_children():
    seen: dict[str, str] = {}
    for _, rows in _rows():
        derived = derived_hashes(rows)
        for pid, sha in derived.items():
            assert next(r for r in rows if r["id"] == pid)["sha256"] == sha
            assert sha not in seen, f"{pid} and {seen.get(sha)} share a hash"
            seen[sha] = pid


def test_container_hash_rule():
    kids = [("t:a(1)", text_sha256("One.")), ("t:a(2)", text_sha256("Two."))]
    h = container_sha256(kids)
    body = "".join(f"{i} {s}\n" for i, s in kids)
    assert h == sha256_hex("lexcore-container/1\n" + body)
    assert h != text_sha256(body)  # the tag keeps it apart from a text hash
    assert h != container_sha256(list(reversed(kids)))  # order matters
    assert h != container_sha256([kids[0], ("t:a(2)", text_sha256("Two!"))])
    assert container_sha256([]) != EMPTY_SHA256


def test_nested_containers_resolve_bottom_up():
    rows = [
        {"id": "a", "path": ["a"], "sha256": "", "container": True},
        {"id": "a1", "path": ["a", "1"], "sha256": "", "container": True},
        {"id": "a1x", "path": ["a", "1", "x"], "sha256": text_sha256("X.")},
        {"id": "a2", "path": ["a", "2"], "sha256": text_sha256("Two.")},
    ]
    d = derived_hashes(rows)
    assert d["a1"] == container_sha256([("a1x", text_sha256("X."))])
    assert d["a"] == container_sha256([("a1", d["a1"]), ("a2", text_sha256("Two."))])


def test_show_container_json(capsys):
    assert main(["show", ART12, "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["container"] is True and out["text"] == ""
    assert out["sha256"] != EMPTY_SHA256 and out["sha256_verified"] is True
    assert out["children"] and all(c.startswith(f"{ART12}(") for c in out["children"])
    assert main(["show", ART12]) == 0
    assert "derived from its children" in capsys.readouterr().out
    assert main(["show", "legislation-uk:ukpga/2000/8/section/21(2)(a)", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["container"] is False


def test_container_marker_covers_the_whole_container():
    rows = {p.id: p for p in read_jsonl(CORPUS / "legislation-uk/uksi-2005-1529.jsonl")}
    p = rows["legislation-uk:uksi/2005/1529/article/12"]
    assert p.container
    (m,) = p.exception_markers
    assert m.marker_id == "mc8c4443a2c" and m.span is None and m.text == ""


def test_corpus_recomputes_a_container_hash():
    c = Corpus.from_provisions(read_jsonl(CORPUS / AI_ACT))
    assert c.computed_sha256(ART12) == c.sha256_of(ART12)
    assert c.get(ART12).computed_sha256() is None  # no text of its own to hash


@pytest.fixture
def corpus_copy(tmp_path):
    root = tmp_path / "repo"
    (root / "index").mkdir(parents=True)
    shutil.copytree(CORPUS, root / "corpus")
    shutil.copy(REPO / "index" / "registry.json", root / "index" / "registry.json")
    return root / "corpus"


def _amend_child(corpus, rederive: bool) -> tuple[str, str]:
    """Change the text of a paragraph of art12 (re-hashing it, as a re-fetch would)."""
    f = corpus / AI_ACT
    rows = read_corpus(f)
    old = next(r for r in rows if r["id"] == ART12)["sha256"]
    child = next(r for r in rows if r["id"].startswith(f"{ART12}(") and r["text"])
    child["text"] += " As amended."
    child["sha256"] = text_sha256(child["text"])
    if rederive:
        mark_containers(rows)
    write_corpus(rows, f)
    write_manifest(corpus)
    return old, next(r for r in rows if r["id"] == ART12)["sha256"]


def test_verify_catches_a_container_hash_that_ignores_its_children(corpus_copy):
    _amend_child(corpus_copy, rederive=False)
    rep = verify(corpus_copy)
    assert any(e.startswith(f"{ART12}: sha256") and "children derive" in e for e in rep.errors)


def test_a_pin_on_a_container_detects_a_change_to_a_child(corpus_copy):
    old, new = _amend_child(corpus_copy, rederive=True)
    assert old != new and verify(corpus_copy).ok
    # the registry check rejects a pin taken before the change
    root = corpus_copy.parent
    reg = json.loads((root / "index" / "registry.json").read_text())
    reg["modules"][0]["citations"].append(
        {"decl": "T.pin", "id": ART12, "provision_sha256": old, "sha256": old}
    )
    (root / "index" / "registry.json").write_text(json.dumps(reg))
    assert any(f"pin of {ART12} is {old}" in e for e in registry.check(root))
    # and drift reports the container as changed, not only its paragraph
    entry = {"path": AI_ACT, "source": "eurlex", "doc": "32024R1689"}
    d = drift.compare(entry, read_corpus(CORPUS / AI_ACT), read_corpus(corpus_copy / AI_ACT))
    changed = {c["id"]: c for c in d.changed}
    assert changed[ART12]["pinned_sha256"] == old and changed[ART12]["source_sha256"] == new


def test_verify_rejects_unmarked_empty_text(corpus_copy):
    f = corpus_copy / AI_ACT
    rows = read_corpus(f)
    r = next(r for r in rows if r["id"] == ART12)
    del r["container"]
    r["sha256"] = EMPTY_SHA256
    write_corpus(rows, f)
    write_manifest(corpus_copy)
    rep = verify(corpus_copy)
    assert any(e.startswith(f"{ART12}: empty text") for e in rep.errors)


def test_verify_rejects_a_bad_container(corpus_copy):
    f = corpus_copy / "legislation-uk/uksi-2005-1529.jsonl"
    rows = read_corpus(f)
    art12 = next(r for r in rows if r["id"] == "legislation-uk:uksi/2005/1529/article/12")
    art12["exception_markers"][0]["span"] = [0, 0]  # the old zero-width span
    leaf = next(r for r in rows if r["text"] and not r.get("container"))
    leaf["container"] = True  # a container with text is not a container
    write_corpus(rows, f)
    write_manifest(corpus_copy)
    errs = verify(corpus_copy).errors
    assert any("mc8c4443a2c: a marker on a container must have span null" in e for e in errs)
    assert any(e.startswith(f"{leaf['id']}: marked container but has text") for e in errs)
