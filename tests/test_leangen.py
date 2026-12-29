import re

from lexcore import leangen
from lexcore.corpus import Provision, read_jsonl
from lexcore.ingest.manifest import load_manifest

from .conftest import CORPUS, REPO


def test_generated_lean_is_fresh():
    assert leangen.stale_files(REPO) == [], "run `lexcore gen-lean` and commit"


def test_provision_docstring_leads_with_citation_then_body():
    entry = next(
        e
        for e in load_manifest(CORPUS)["docs"]
        if e["path"] == "legislation-uk/ukpga-2000-8-section-21.jsonl"
    )
    p = next(
        p
        for p in read_jsonl(CORPUS / entry["path"])
        if p.id == "legislation-uk:ukpga/2000/8/section/21(1)"
    )

    assert leangen.provision_docstring(p) == (
        f"/-- ukpga/2000/8/section/21(1) — Restrictions on financial promotion. "
        "— as of 2026-07-15\n"
        "<https://www.legislation.gov.uk/ukpga/2000/8/section/21/1>\n"
        "sha256: 1c6a6803549c0b3aca88a9b47345508ecf2ed070cb6fd8c6b93913582186f866\n"
        f"\n{p.text}\n-/"
    )


def test_every_provision_docstring_has_header_then_expected_body():
    count = 0
    for entry in load_manifest(CORPUS)["docs"]:
        for p in read_jsonl(CORPUS / entry["path"]):
            doc = leangen.provision_docstring(p)
            lines = doc.splitlines()
            assert lines[0].startswith(f"/-- {p.doc}")
            assert lines[0].endswith(f"as of {p.as_of}")
            assert lines[1] == f"<{p.source_url}>"
            assert lines[2] == f"sha256: {p.sha256}"
            assert lines[3] == ""
            assert lines[-1] == "-/"
            body = "\n".join(lines[4:-1])
            if p.container:
                assert body.startswith("(container: no text of its own;")
                if p.text:
                    assert leangen.doc_comment(p.text) not in doc
            elif p.store_text:
                expected = leangen.doc_comment(p.text) if p.text else "(no text of its own"
                assert expected in body
            else:
                assert body == "(text not redistributed: see the source URL)"
            if not p.store_text and p.text:
                assert p.text not in doc
            count += 1
    assert count > 4000


def test_provision_docstring_respects_store_text_and_containers():
    def provision(**overrides):
        values = {
            "id": "test:s1",
            "source": "test",
            "doc": "Test Act s1",
            "path": ["s1"],
            "kind": "rule",
            "heading": "Test section",
            "text": "Sensitive provision body text.",
            "sha256": "a" * 64,
            "source_url": "https://example.test/s1",
            "as_of": "2026-01-01",
            "store_text": True,
        }
        values.update(overrides)
        return Provision(**values)

    assert "Sensitive provision body text." in leangen.provision_docstring(provision())

    hidden = leangen.provision_docstring(provision(store_text=False))
    assert "Sensitive provision body text." not in hidden
    assert "(text not redistributed: see the source URL)" in hidden

    container = leangen.provision_docstring(provision(container=True, text=""))
    assert "(container: no text of its own;" in container

    empty = leangen.provision_docstring(provision(text="", store_text=True))
    assert "(no text of its own: a heading or container)" in empty


def test_emitted_corpus_keeps_provision_text_under_citation_header():
    entry = next(
        e
        for e in load_manifest(CORPUS)["docs"]
        if e["path"] == "legislation-uk/ukpga-2000-8-section-21.jsonl"
    )
    provs = read_jsonl(CORPUS / entry["path"])
    rendered = leangen.emit_doc(entry, provs)

    for p in provs:
        assert leangen.provision_docstring(p) in rendered
        if p.store_text and not p.container:
            assert leangen.doc_comment(p.text) in rendered


def test_names_are_unique_valid_identifiers():
    ident = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
    for entry in load_manifest(CORPUS)["docs"]:
        provs = read_jsonl(CORPUS / entry["path"])
        names = leangen.names_for(provs)
        assert len(set(names.values())) == len(provs)
        assert all(ident.match(n) for n in names.values())
        mod, rel = leangen.module_path(entry["source"], entry["doc"])
        assert rel == mod.replace(".", "/") + ".lean"


def test_known_names():
    def name(path):
        entry = next(e for e in load_manifest(CORPUS)["docs"] if e["path"] == path)
        provs = {p.id: p for p in read_jsonl(CORPUS / path)}
        return entry, leangen.names_for(list(provs.values()))

    e, n = name("legislation-uk/ukpga-2000-8-section-21.jsonl")
    assert leangen.module_path(e["source"], e["doc"])[0] == (
        "Lexcore.Corpus.LegislationUK.Ukpga_2000_8_s21"
    )
    assert n["legislation-uk:ukpga/2000/8/section/21(2A)"] == "s21_2A"
    assert n["legislation-uk:ukpga/2000/8/section/21(1)(a)"] == "s21_1_a"
    e, n = name("ecfr/17-CFR-230.144.jsonl")
    assert leangen.module_path(e["source"], e["doc"])[0] == "Lexcore.Corpus.Ecfr.CFR17_230_144"
    assert n["ecfr:17-CFR-230.144(d)(1)(ii)"] == "s230_144_d_1_ii"
    e, n = name("uscode/15-USC-77q.jsonl")
    assert leangen.module_path(e["source"], e["doc"])[0] == "Lexcore.Corpus.Uscode.USC15_77q"
    assert n["uscode:15-USC-77q(b)"] == "s77q_b"
    e, n = name("eurlex/32023R1114.jsonl")
    assert n["eurlex:32023R1114:art63(5)(a)"] == "art63_5_a"


def test_generated_pins_match_corpus():
    text = (REPO / "Lexcore/Corpus/LegislationUK/Ukpga_2000_8_s21.lean").read_text()
    for p in read_jsonl(CORPUS / "legislation-uk/ukpga-2000-8-section-21.jsonl"):
        assert f'id := "{p.id}"' in text and f'sha256 := "{p.sha256}"' in text
