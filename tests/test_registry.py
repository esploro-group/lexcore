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


# Cited provisions with exception markers but no observation on that exact provision, as of when
# the check was added. The reason names the nearest carve-out, cross-reference or scope observation
# on an enclosing or inner provision (as in check_marker_coverage). Whether it really accounts for
# the marker is a legal reading. Remove an entry once the provision has its own observation.
KNOWN_MARKER_GAPS = {
    "Lexcore.AU.CorpAct.S911A": {
        "legislation-au:C2004A00818/section/911A(2)(g)(i)": (
            "enclosing 911A(2)(g): au.corporations-act.s911A.2-g-apra-wholesale"
        ),
        "legislation-au:C2004A00818/section/911A(2)(g)(ii)": (
            "enclosing 911A(2)(g): au.corporations-act.s911A.2-g-apra-wholesale"
        ),
    },
    "Lexcore.HK.SFO.S114": {
        "hkel:en/cap571/section/114(2)(b)": ("enclosing 114(2): hk.sfo.s114.2-exempt-classes"),
        "hkel:en/cap571/section/114(2)(c)": ("enclosing 114(2): hk.sfo.s114.2-exempt-classes"),
        "hkel:en/cap571/section/114(4)(a)": ("enclosing 114(4): hk.sfo.s114.4-exempt-individuals"),
        "hkel:en/cap571/section/114(4)(b)": ("enclosing 114(4): hk.sfo.s114.4-exempt-individuals"),
        "hkel:en/cap571/section/114(4)(b)(i)": (
            "enclosing 114(4): hk.sfo.s114.4-exempt-individuals"
        ),
        "hkel:en/cap571/section/114(4)(c)": ("enclosing 114(4): hk.sfo.s114.4-exempt-individuals"),
    },
    "Lexcore.UK.FPO.Investors": {
        "legislation-uk:uksi/2005/1529/article/48(1)(c)": (
            "enclosing 48(1): uk.fpo.plugs-into-s21-5"
        ),
        "legislation-uk:uksi/2005/1529/article/48(7)(a)": (
            "enclosing 48(7): uk.fpo.art48.indication-words"
        ),
        "legislation-uk:uksi/2005/1529/article/50": ("inner 50(2): uk.fpo.art50.exemption"),
        "legislation-uk:uksi/2005/1529/article/50(2)(c)": (
            "enclosing 50(2): uk.fpo.art50.exemption"
        ),
        "legislation-uk:uksi/2005/1529/article/50A(3)(a)": (
            "enclosing 50A(3): uk.fpo.art50A.exemption"
        ),
        "legislation-uk:uksi/2005/1529/article/50A(3)(b)": (
            "enclosing 50A(3): uk.fpo.art50A.exemption"
        ),
    },
    "Lexcore.UK.FSMA.S21": {
        "legislation-uk:ukpga/2000/8/section/21(2)": (
            "inner 21(2)(b): uk.fsma.s21.approved-content-limb"
        ),
    },
    "Lexcore.US.CFR17.Rule144": {
        "ecfr:17-CFR-230.144(b)": (
            "inner 17-CFR-230.144(b)(2): us.cfr17.rule144.affiliates-out-of-scope"
        ),
    },
    "Lexcore.US.CFR17.Rule144Conditions": {
        "ecfr:17-CFR-230.144(c)(1)(i)": (
            "enclosing 17-CFR-230.144(c): us.cfr17.rule144.conditions.current-public-information"
        ),
        "ecfr:17-CFR-230.144(e)(1)(ii)": (
            "enclosing 17-CFR-230.144(e): us.cfr17.rule144.conditions.volume-except"
        ),
        "ecfr:17-CFR-230.144(e)(2)": (
            "enclosing 17-CFR-230.144(e): us.cfr17.rule144.conditions.volume-except"
        ),
        "ecfr:17-CFR-230.144(f)(3)(i)": (
            "enclosing 17-CFR-230.144(f)(3): us.cfr17.rule144.conditions.manner-exclusions"
        ),
        "ecfr:17-CFR-230.144(f)(3)(ii)": (
            "enclosing 17-CFR-230.144(f)(3): us.cfr17.rule144.conditions.manner-exclusions"
        ),
        "ecfr:17-CFR-230.144(i)(1)(i)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
        "ecfr:17-CFR-230.144(i)(1)(i)(A)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
        "ecfr:17-CFR-230.144(i)(1)(i)(B)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
        "ecfr:17-CFR-230.144(i)(1)(i)(B)(1)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
        "ecfr:17-CFR-230.144(i)(1)(i)(B)(2)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
        "ecfr:17-CFR-230.144(i)(1)(i)(B)(3)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
        "ecfr:17-CFR-230.144(i)(1)(ii)": (
            "enclosing 17-CFR-230.144(i)(1): us.cfr17.rule144.conditions.shell-definition"
        ),
    },
    "Lexcore.US.CFR17.Rule504": {
        "ecfr:17-CFR-230.508(a)(1)": (
            "enclosing 17-CFR-230.508(a): us.cfr17.rule504.508-conditions"
        ),
        "ecfr:17-CFR-230.508(a)(3)": (
            "enclosing 17-CFR-230.508(a): us.cfr17.rule504.508-conditions"
        ),
    },
}


def _marker_gaps(reg, corpus):
    """(module, provision id) -> marker texts, for each provision a module cites that has exception
    markers but is not the ``provision`` of any observation in the same module."""
    gaps = {}
    for m in reg["modules"]:
        observed = {o["provision"] for o in m["observations"]}
        for cit in m["citations"]:
            p = corpus.get(cit["id"])
            if p and p.exception_markers and p.id not in observed:
                gaps[m["module"], p.id] = [mk.text or mk.kind for mk in p.exception_markers]
    return gaps


def _known_marker_gaps():
    return {(module, pid) for module, pids in KNOWN_MARKER_GAPS.items() for pid in pids}


def _marker_gap_errors(reg, corpus):
    gaps, known = _marker_gaps(reg, corpus), _known_marker_gaps()
    new = [
        f"{module}: cites {pid}, whose exception markers {texts} have no observation"
        for (module, pid), texts in gaps.items()
        if (module, pid) not in known
    ]
    closed = [f"{m}: {pid} is no longer a gap" for m, pid in sorted(known - gaps.keys())]
    return new + closed


def test_cited_exception_markers_have_an_observation():
    assert _marker_gap_errors(registry.load(REPO), registry.load_corpus(REPO / "corpus")) == []


def test_missing_marker_observation_is_reported():
    reg = registry.load(REPO)
    pid = "legislation-uk:ukpga/2000/8/section/21(3)"
    module = next(m for m in reg["modules"] if m["module"] == "Lexcore.UK.FSMA.S21")
    module["observations"] = [o for o in module["observations"] if o["provision"] != pid]

    (error,) = _marker_gap_errors(reg, registry.load_corpus(REPO / "corpus"))
    assert error.startswith(f"Lexcore.UK.FSMA.S21: cites {pid}, whose exception markers [")


def test_closed_marker_gap_must_leave_the_known_list():
    reg = registry.load(REPO)
    module, pid = min(_known_marker_gaps())
    m = next(m for m in reg["modules"] if m["module"] == module)
    m["observations"].append({"provision": pid})

    errors = _marker_gap_errors(reg, registry.load_corpus(REPO / "corpus"))
    assert errors == [f"{module}: {pid} is no longer a gap"]
