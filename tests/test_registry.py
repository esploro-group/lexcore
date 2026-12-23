import json
import shutil

from lexcore import registry

from .conftest import REPO


def test_committed_registry_checks_against_corpus():
    assert registry.check(REPO) == []
    reg = registry.load(REPO)
    mods = {m["module"] for m in reg["modules"]}
    assert {"Lexcore.UK.FSMA.S21", "Lexcore.US.CFR17.Rule144"} <= mods


def test_every_observation_kind_and_field():
    for m in registry.load(REPO)["modules"]:
        for o in m["observations"]:
            assert o["kind"] in registry.KINDS
            for k in ("quote", "interpretation", "effect", "provision", "sha256"):
                assert o[k], (o["id"], k)


def _tampered(tmp_path, mutate):
    root = tmp_path / "repo"
    (root / "index").mkdir(parents=True)
    shutil.copytree(REPO / "corpus", root / "corpus")
    reg = registry.load(REPO)
    mutate(reg)
    (root / "index" / "registry.json").write_text(json.dumps(reg))
    return registry.check(root)


def test_paraphrased_quote_is_rejected(tmp_path):
    def mutate(reg):
        reg["modules"][0]["observations"][0]["quote"] = "words the provision does not contain"

    errs = _tampered(tmp_path, mutate)
    assert any("not verbatim" in e for e in errs)


def test_stale_pin_is_rejected(tmp_path):
    def mutate(reg):
        reg["modules"][0]["citations"][0]["sha256"] = "0" * 64

    errs = _tampered(tmp_path, mutate)
    assert any("pin of" in e for e in errs)


def test_citers_index():
    c = registry.citers(REPO)
    refs = c["legislation-uk:ukpga/2000/8/section/21(3)"]
    assert {r["module"] for r in refs} == {"Lexcore.UK.FSMA.S21"}
    assert any(r["what"].startswith("observation") for r in refs)
    text = registry.render_observations(REPO, "Lexcore.UK")
    assert "[scope] uk.fsma.s21.territorial-limit" in text


def test_render_observations_markdown_fixture(tmp_path):
    root = tmp_path / "repo"
    (root / "index").mkdir(parents=True)
    reg = {
        "schema": "lexcore-registry/1",
        "modules": [
            {
                "module": "Lexcore.Example.Rule",
                "citations": [],
                "observations": [
                    {
                        "id": "ex.rule.test-obs",
                        "kind": "ambiguity",
                        "provision": "example:doc/section/1",
                        "sha256": "a" * 64,
                        "provision_sha256": "a" * 64,
                        "source_url": "https://example.test/doc#s1",
                        "quote": "A firm must keep records.",
                        "interpretation": "Applies to every regulated firm.",
                        "alternatives": [
                            {
                                "reading": "Limit to retail firms only.",
                                "rejected_because": "The section text draws no retail boundary.",
                            },
                            {
                                "reading": "Make recordkeeping optional.",
                                "rejected_because": "'must' is mandatory.",
                            },
                        ],
                        "effect": "Sets `mustKeepRecords = true`.",
                        "affects": ["Lexcore.Example.Rule.mustKeepRecords"],
                        "decl": "Lexcore.Example.Rule.obs1",
                    }
                ],
            }
        ],
    }
    (root / "index" / "registry.json").write_text(json.dumps(reg), encoding="utf-8")

    md = registry.render_observations_markdown(root, "Lexcore.Example")
    assert "### `ex.rule.test-obs` (`ambiguity`)" in md
    assert "[`example:doc/section/1`](https://example.test/doc#s1)" in md
    assert "> A firm must keep records." in md
    assert "**Interpretation:** Applies to every regulated firm." in md
    assert "**Alternatives rejected:**" in md
    assert (
        "- Limit to retail firms only. — rejected: The section text draws no retail boundary." in md
    )
    assert "- Make recordkeeping optional. — rejected: 'must' is mandatory." in md
    assert "**Effect:** Sets `mustKeepRecords = true`." in md
    assert "**Affects:** `Lexcore.Example.Rule.mustKeepRecords`" in md
