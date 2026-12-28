"""Segmentation, ids, kinds and cross-reference resolution on saved raw samples (no network)."""

from pathlib import Path

import pytest

lxml = pytest.importorskip("lxml")  # the source parsers need the ingest extra

from lexcore.hashing import child_ids  # noqa: E402
from lexcore.ingest.sources import ecfr, eurlex, fca, legislation_uk, uscode  # noqa: E402

RAW = Path(__file__).parent / "fixtures" / "raw"


def by_id(provs):
    return {p["id"]: p for p in provs}


def markers(p, kind):
    return [m for m in p["exception_markers"] if m["kind"] == kind]


# -- eCFR ------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def regbi():
    return by_id(
        ecfr.parse_section_xml((RAW / "ecfr-240.15l-1.xml").read_bytes(), "17", "2019-09-10")
    )


@pytest.fixture(scope="module")
def regd501():
    return by_id(
        ecfr.parse_section_xml((RAW / "ecfr-230.501.xml").read_bytes(), "17", "2025-02-18")
    )


def test_ecfr_paragraph_hierarchy(regbi):
    p = regbi["ecfr:17-CFR-240.15l-1(a)(2)(ii)"]
    assert p["path"] == ["240.15l-1", "(a)", "(2)", "(ii)"]
    assert p["heading"] == "Care obligation"
    assert p["text"].startswith("The broker, dealer, or natural person")
    # combined labels in one <P>: "(C)(<I>1</I>) Identify ..." -> (C) and (C)(1)
    assert "ecfr:17-CFR-240.15l-1(a)(2)(iii)(C)(1)" in regbi
    assert regbi["ecfr:17-CFR-240.15l-1(a)(2)(iii)(C)"]["text"] == ""
    # "(a) Best interest obligation. (1) A broker ..." -> heading on (a), text on (a)(1)
    assert regbi["ecfr:17-CFR-240.15l-1(a)"]["heading"] == "Best interest obligation"
    assert regbi["ecfr:17-CFR-240.15l-1(a)(1)"]["text"].startswith("A broker, dealer")
    assert len(regbi) == 28


def test_ecfr_numbering_restarts_under_each_definition():
    xml = """<DIV8 N="99.1" TYPE="SECTION">
      <HEAD>§ 99.1 Definitions.</HEAD>
      <P>For this example:</P>
      <P><I>Palette</I> means a set of colors:</P>
      <P>(1) Red.</P>
      <P>(2) Blue.</P>
      <P><I>Brush</I> means a tool.</P>
      <P><I>Paint box</I> means a container with:</P>
      <P>(1) A lid:</P>
      <P>(i) Small.</P>
      <P>(ii) Large.</P>
      <P>(2) A tray:</P>
      <P>(i) Shallow.</P>
    </DIV8>"""
    rows = ecfr.parse_section_xml(xml, "17", "2026-01-01")
    root = "ecfr:17-CFR-99.1"
    palette = root + "[def:palette]"
    brush = root + "[def:brush]"
    box = root + "[def:paint-box]"
    provs = by_id(rows)
    assert provs[root]["text"] == "For this example:"
    assert provs[palette + "(2)"]["text"] == "Blue."
    assert provs[brush]["text"] == "Brush means a tool."
    assert provs[box + "(1)(ii)"]["heading"] == "Paint box"
    assert len({tuple(p["path"]) for p in rows}) == len(rows)
    children = child_ids((p["id"], p["path"]) for p in rows)
    assert children[root] == [palette, brush, box]
    assert children[palette] == [palette + "(1)", palette + "(2)"]
    assert children[brush] == []
    assert children[box] == [box + "(1)", box + "(2)"]
    assert children[box + "(1)"] == [box + "(1)(i)", box + "(1)(ii)"]
    assert children[box + "(2)"] == [box + "(2)(i)"]


def test_ecfr_colliding_definition_slugs_keep_distinct_children():
    xml = """<DIV8 N="99.3" TYPE="SECTION">
      <HEAD>§ 99.3 Definitions.</HEAD>
      <P><I>Swap</I> means the first case:</P>
      <P>(1) First item.</P>
      <P><I>SWAP</I> includes the second case:</P>
      <P>(1) Second item.</P>
      <P>(i) Nested item.</P>
      <P><I>Swap</I> means the third case.</P>
      <P><I>Swap 2</I> means a different term.</P>
    </DIV8>"""
    rows = ecfr.parse_section_xml(xml, "17", "2026-01-01")
    root = "ecfr:17-CFR-99.3"
    first = root + "[def:swap]"
    second = first + "[dup-2]"
    children = child_ids((p["id"], p["path"]) for p in rows)
    assert children[root] == [first, second, first + "[dup-3]", root + "[def:swap-2]"]
    assert children[first] == [first + "(1)"]
    assert children[second] == [second + "(1)"]
    assert children[second + "(1)"] == [second + "(1)(i)"]


def test_ecfr_italic_continuation_stays_with_its_paragraph():
    xml = """<DIV8 N="99.2" TYPE="SECTION">
      <HEAD>§ 99.2 Definitions.</HEAD>
      <P>(a) A sample.</P>
      <P><I>For example,</I> a small one.</P>
    </DIV8>"""
    rows = ecfr.parse_section_xml(xml, "17", "2026-01-01")
    assert len(rows) == 2
    assert rows[1]["text"] == "A sample. For example, a small one."


def test_ecfr_kinds(regbi, regd501):
    assert regbi["ecfr:17-CFR-240.15l-1(b)(1)"]["kind"] == "definition"
    assert regbi["ecfr:17-CFR-240.15l-1(a)(1)"]["kind"] == "rule"
    assert regd501["ecfr:17-CFR-230.501(a)(5)[note-1]"]["kind"] == "guidance"


def test_ecfr_letter_i_versus_roman_i(regd501):
    # (h) Issuer ... (i) Purchaser representative: the letter (i), not roman (i) under (h)
    assert regd501["ecfr:17-CFR-230.501(i)"]["heading"] == "Purchaser representative"
    assert "ecfr:17-CFR-230.501(i)(1)(iii)" in regd501
    # roman (i) under (a)(5)
    assert "ecfr:17-CFR-230.501(a)(5)(i)(A)" in regd501
    assert "ecfr:17-CFR-230.501(j)" in regd501


def test_ecfr_notes_attach_to_their_target(regd501):
    assert regd501["ecfr:17-CFR-230.501(a)(8)[note-1]"]["path"][-1] == "note-1"
    assert "ecfr:17-CFR-230.501[note-3]" in regd501


def test_ecfr_cross_ref_exception_resolves(regd501):
    p = regd501["ecfr:17-CFR-230.501(a)(5)(i)"]
    (m,) = markers(p, "cross_ref_exception")
    assert m["text"] == "Except as provided in paragraph (a)(5)(ii) of this section"
    assert m["refs"] == ["ecfr:17-CFR-230.501(a)(5)(ii)"]


def test_ecfr_reference_lists_expand(regd501):
    refs = regd501["ecfr:17-CFR-230.501(a)(9)"]["refs"]
    for x in ("(a)(1)", "(a)(2)", "(a)(3)", "(a)(7)", "(a)(8)"):
        assert f"ecfr:17-CFR-230.501{x}" in refs
    assert "ecfr:17-CFR-230.506(b)(2)(ii)" in regd501["ecfr:17-CFR-230.501(a)(7)"]["refs"]


def test_ecfr_place_label_lookahead():
    st = []
    for lab, nxt in [("h", ("1", False)), ("1", ("i", False)), ("i", ("ii", False))]:
        st = ecfr.place_label(st, lab, False, nxt)
    assert [lv.type for lv in st] == ["alpha", "num", "roman"]
    st = ecfr.place_label(st[:1], "i", False, ("j", False))  # (h) then (i) then (j)
    assert [lv.type for lv in st] == ["alpha"]


# -- legislation.gov.uk ----------------------------------------------------------------------


@pytest.fixture(scope="module")
def fsma():
    provs, meta = legislation_uk.parse_xml(
        (RAW / "legislation-ukpga-2000-8-section-21.xml").read_bytes(),
        "ukpga/2000/8/section/21",
        "x",
    )
    return by_id(provs), meta


@pytest.fixture(scope="module")
def fpo():
    provs, _ = legislation_uk.parse_xml(
        (RAW / "legislation-uksi-2005-1529-excerpt.xml").read_bytes(), "uksi/2005/1529", "x"
    )
    return by_id(provs)


def test_uk_ids_and_as_of(fsma):
    provs, meta = fsma
    assert meta.as_of == "2026-07-15" and meta.licence == "OGL-3.0"
    assert "legislation-uk:ukpga/2000/8/section/21(2)(a)" in provs
    assert (
        provs["legislation-uk:ukpga/2000/8/section/21(2)"]["source_url"]
        == "https://www.legislation.gov.uk/ukpga/2000/8/section/21/2"
    )


def test_uk_s21_2_is_a_carve_out_of_21_1(fsma):
    p = fsma[0]["legislation-uk:ukpga/2000/8/section/21(2)"]
    assert p["text"] == "But subsection (1) does not apply if—"
    assert markers(p, "does_not_apply")
    (ex,) = markers(p, "exemption")
    assert ex["refs"] == ["legislation-uk:ukpga/2000/8/section/21(1)"]
    # the list items under an excluding lead-in are part of the exclusion
    assert markers(fsma[0]["legislation-uk:ukpga/2000/8/section/21(2)(a)"], "exemption")


def test_uk_fpo_article_ids_refs_and_gb_text(fpo):
    p = fpo["legislation-uk:uksi/2005/1529/article/12(1)"]
    # extent-specific <Repeal Extent="E+W+S"> words dropped: GB wording only
    assert p["text"].startswith("Subject to paragraphs (2), (7) and (8), the financial promotion")
    (st,) = markers(p, "subject_to")
    assert st["refs"] == [f"legislation-uk:uksi/2005/1529/article/12({n})" for n in (2, 7, 8)]
    assert markers(p, "exemption")  # Part IV "Exempt communications" heading


def test_uk_exclusion_items_inherit_exemption(fpo):
    item = fpo["legislation-uk:uksi/2005/1529/schedule/1/paragraph/26F(3)(b)"]
    assert item["text"] == "electronic money;"
    assert markers(item, "exemption")


# The s21 response of 2026-12-18 12:41Z (#95): metadata and a <?largeData?> note, no text. The
# copy keeps 2 of its 38 unapplied effects, with their effect IDs replaced (the served
# key-<32 hex> form trips secret scanning); everything else is as served.
S21_LARGEDATA = RAW / "legislation-ukpga-2000-8-section-21-largedata.xml"


def test_uk_largedata_placeholder_is_a_fetch_error_not_a_parse_error():
    with pytest.raises(legislation_uk.TextWithheld) as exc:
        legislation_uk.parse_xml(S21_LARGEDATA.read_bytes(), "ukpga/2000/8/section/21", "x")
    assert isinstance(exc.value, legislation_uk.FetchError)
    assert "metadata only for ukpga/2000/8/section/21" in str(exc.value)
    assert "the data can not be returned due its size" in str(exc.value)


def test_uk_largedata_placeholder_in_a_drift_check():
    from types import SimpleNamespace

    from lexcore import drift
    from lexcore.ingest.manifest import load_manifest

    corpus = Path(__file__).resolve().parents[2] / "corpus"
    (entry,) = [d for d in load_manifest(corpus)["docs"] if d["doc"] == "ukpga/2000/8/section/21"]

    class Placeholder:
        def get(self, url, accept=None, headers=None):
            return SimpleNamespace(content=S21_LARGEDATA.read_bytes(), retrieved_at="x")

    r = drift.check_doc(corpus, entry, Placeholder())
    assert r.status == "error"
    assert r.reason.startswith("fetch failed: legislation.gov.uk sent metadata only")


# -- EUR-Lex ---------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def mica():
    return by_id(
        eurlex.parse_files(
            (RAW / "eurlex-32023R1114-oj-excerpt.html").read_bytes(),
            (RAW / "eurlex-32023R1114-consolidated-excerpt.html").read_bytes(),
            "32023R1114",
            "2024-01-09",
        )
    )


def test_eurlex_ids_kinds_and_versions(mica):
    assert mica["eurlex:32023R1114:rec1"]["kind"] == "recital"
    assert mica["eurlex:32023R1114:rec1"]["as_of"] == "2023-06-09"  # from the OJ original
    assert mica["eurlex:32023R1114:art4(1)"]["as_of"] == "2024-01-09"  # consolidated version
    assert "eurlex:32023R1114:art2(2)(f)" in mica
    assert mica["eurlex:32023R1114:art4"]["heading"].startswith("Offers to the public")


def test_eurlex_trailing_subparagraph_belongs_to_paragraph(mica):
    assert mica["eurlex:32023R1114:art4"]["text"] == ""
    p3 = mica["eurlex:32023R1114:art4(3)"]
    assert "For the purposes of point (a) of the first subparagraph" in p3["text"]
    assert "eurlex:32023R1114:art4(3)(a)" in p3["refs"]


def test_eurlex_refs_and_markers(mica):
    p = mica["eurlex:32023R1114:art4(2)"]
    assert p["refs"][:4] == [f"eurlex:32023R1114:art4(1)({x})" for x in "bcdf"]
    assert markers(p, "does_not_apply") and markers(p, "exemption")
    assert "eurlex:32023R1114:art47" in mica["eurlex:32023R1114:art2(2)(b)"]["refs"]


def test_eurlex_oj_layout_parses_without_consolidation():
    provs = by_id(
        eurlex.parse_files(
            (RAW / "eurlex-32023R1114-oj-excerpt.html").read_bytes(), None, "32023R1114", None
        )
    )
    assert provs["eurlex:32023R1114:art4(1)(g)"]["text"].startswith(
        "complies with the requirements"
    )
    assert provs["eurlex:32023R1114:art4(1)"]["as_of"] == "2023-06-09"


_CONS_ANNEX = b"""<html><body><div id="anx_III">
<p class="title-annex-1">ANNEX III</p>
<p class="title-annex-2">High-risk AI systems referred to in Article 6(2)</p>
<p class="norm">High-risk AI systems pursuant to Article 6(2) are the AI systems listed in any of
the following areas:</p>
<div class="grid-container grid-list"><div class="list grid-list-column-1"><span>5. </span></div>
<div class="grid-list-column-2"><p class="norm">Access to and enjoyment of essential private
services:</p>
<div class="grid-container grid-list"><div class="list grid-list-column-1"><span>(b) </span></div>
<div class="grid-list-column-2"><p class="norm">AI systems intended to be used to evaluate the
creditworthiness of natural persons;</p></div></div></div></div>
</div></body></html>"""

_OJ_ANNEX = b"""<html><head><meta charset="utf-8"/></head><body>
<div class="eli-container" id="anx_\xc2\xa0I">
<p class="oj-doc-ti">ANNEX I</p><p class="oj-doc-ti">Indicative list of risk variables</p>
<p class="oj-normal">The following is a non-exhaustive list of risk variables:</p>
<table><tbody><tr><td><p class="oj-normal">(a)</p></td>
<td><p class="oj-normal">Customer risk variables:</p></td></tr></tbody></table>
</div></body></html>"""


def test_eurlex_annexes_consolidated_layout():
    drafts = {d.id: d for d in eurlex.parse_annexes(_CONS_ANNEX, "32024R1689", "u", True)}
    assert list(drafts) == [
        "eurlex:32024R1689:anxIII",
        "eurlex:32024R1689:anxIII(5)",
        "eurlex:32024R1689:anxIII(5)(b)",
    ]
    assert drafts["eurlex:32024R1689:anxIII"].heading.startswith("High-risk AI systems")
    assert drafts["eurlex:32024R1689:anxIII"].text.startswith("High-risk AI systems pursuant")
    assert drafts["eurlex:32024R1689:anxIII(5)(b)"].path == ["anxIII", "(5)", "(b)"]


def test_eurlex_annexes_oj_layout():
    drafts = {d.id: d for d in eurlex.parse_annexes(_OJ_ANNEX, "32024R1624", "u", False)}
    assert list(drafts) == ["eurlex:32024R1624:anxI", "eurlex:32024R1624:anxI(a)"]
    assert drafts["eurlex:32024R1624:anxI"].heading == "Indicative list of risk variables"
    assert drafts["eurlex:32024R1624:anxI(a)"].text == "Customer risk variables:"


def test_eurlex_articles_do_not_take_annex_labels():
    # "5." is a label only inside an annex: an article's numbered paragraphs use no-parag.
    assert not eurlex._is_label("5.", annex=False)
    assert eurlex._is_label("5.", annex=True)


class _Resp:
    def __init__(self, content, url):
        self.content, self.final_url, self.retrieved_at = content, url, "2026-12-16T00:00:00Z"


class _Fetcher:
    """Serves the OJ original and a SPARQL list; 404s every consolidated version in ``missing``."""

    def __init__(self, versions, missing):
        self.versions, self.missing = versions, missing

    def get(self, url, accept=None, headers=None):
        import json

        if "sparql" in url:
            rows = [{"celex": {"value": v}} for v in self.versions]
            return _Resp(json.dumps({"results": {"bindings": rows}}).encode(), url)
        celex = url.rsplit("/", 1)[1]
        if celex in self.missing:
            raise eurlex.FetchError(f"HTTP 404 from {url}")
        return _Resp((RAW / "eurlex-32023R1114-oj-excerpt.html").read_bytes(), url)


def test_eurlex_unserved_consolidation_falls_back_to_oj():
    provs, meta = eurlex.ingest(
        "32023R1114", fetcher=_Fetcher(["02023R1114-20230609"], {"02023R1114-20230609"})
    )
    assert meta.as_of == "2023-06-09"
    assert any("not served" in n for n in meta.notes)
    assert any(p["id"] == "eurlex:32023R1114:art4(1)(g)" for p in provs)


def test_eurlex_only_older_consolidation_served_is_refused():
    vs = ["02023R1114-20230609", "02023R1114-20240109"]
    with pytest.raises(eurlex.FetchBlocked):
        eurlex.ingest("32023R1114", fetcher=_Fetcher(vs, {"02023R1114-20240109"}))


@pytest.mark.parametrize(
    "kind,a,b,no,celex",
    [
        ("Directive", "2014", "65", False, "32014L0065"),
        ("Regulation", "1093", "2010", True, "32010R1093"),
        ("Regulation", "2023", "1114", False, "32023R1114"),
        ("Directive", "93", "22", False, "31993L0022"),
    ],
)
def test_act_celex(kind, a, b, no, celex):
    assert eurlex.act_celex(kind, a, b, no) == celex


# -- FCA (synthetic layout fixture; online access is blocked) --------------------------------


@pytest.fixture(scope="module")
def cobs_text():
    return (RAW / "fca-synthetic-COBS-4.txt").read_text()


def test_fca_ids_kinds_and_redaction(cobs_text):
    provs, meta = fca.parse_text(cobs_text, "COBS 4", "2026-12-01", "2026-12-14T00:00:00Z")
    d = by_id(provs)
    assert meta.slug == "COBS-4" and meta.store_text is False
    assert d["fca:COBS 4.12A.1R"]["kind"] == "rule"
    assert d["fca:COBS 4.12A.2G"]["kind"] == "guidance"
    assert d["fca:COBS 4.12A.4E"]["kind"] == "evidential"
    assert "fca:COBS 4.12A.3R(2)(b)" in d
    p = d["fca:COBS 4.12A.1R(2)"]
    assert p["text"] == "" and p["store_text"] is False and len(p["sha256"]) == 64
    dna = markers(p, "does_not_apply")[0]
    assert (
        dna["text"] == "" and dna["span"][1] > dna["span"][0] and dna["marker_id"].startswith("m")
    )
    assert "fca:COBS 4.12A.1R(2)" in d["fca:COBS 4.12A.2G"]["refs"]
    # "Unless COBS 4.12A.5R applies": the carve-out lives in the referenced rule
    (xref,) = markers(d["fca:COBS 4.12A.3R(1)"], "cross_ref_exception")
    assert xref["refs"] == ["fca:COBS 4.12A.5R"]
    assert markers(d["fca:COBS 4.12A.3R(2)(b)"], "subject_to")[0]["refs"] == ["fca:PERG 8.37"]


def test_fca_hydrate_restores_text_and_detects_change(cobs_text):
    provs, _ = fca.parse_text(cobs_text, "COBS 4", "2026-12-01", "x")
    full = fca.hydrate(provs, cobs_text, "COBS 4")
    p = by_id(full)["fca:COBS 4.12A.3R(1)"]
    assert p["text"].startswith("Unless COBS 4.12A.5R applies")
    assert all(m["text"] == p["text"][m["span"][0] : m["span"][1]] for m in p["exception_markers"])
    with pytest.raises(ValueError, match=r"4\.12A\.3R"):
        fca.hydrate(provs, cobs_text.replace("widget warning", "gadget warning"), "COBS 4")


# -- US Code (GovInfo section pages) -----------------------------------------------------------


@pytest.fixture(scope="module")
def sa5():
    provs, meta = uscode.parse_section_html(
        (RAW / "uscode-15-77e.htm").read_bytes(), "15", "https://example/77e"
    )
    return by_id(provs), meta


@pytest.fixture(scope="module")
def sa17():
    provs, _ = uscode.parse_section_html((RAW / "uscode-15-77q.htm").read_bytes(), "15")
    return by_id(provs)


def test_uscode_ids_headings_and_as_of(sa5):
    d, meta = sa5
    assert meta.doc == "15 USC 77e" and meta.as_of == "2025-01-06"
    assert meta.licence == "public-domain"
    assert list(d) == [
        "uscode:15-USC-77e",
        "uscode:15-USC-77e(a)",
        "uscode:15-USC-77e(a)(1)",
        "uscode:15-USC-77e(a)(2)",
        "uscode:15-USC-77e(b)",
        "uscode:15-USC-77e(b)(1)",
        "uscode:15-USC-77e(b)(2)",
        "uscode:15-USC-77e(c)",
        "uscode:15-USC-77e(d)",
        "uscode:15-USC-77e(e)",
    ]
    assert (
        d["uscode:15-USC-77e"]["heading"]
        == "Prohibitions relating to interstate commerce and the mails"
    )
    a = d["uscode:15-USC-77e(a)"]
    assert a["heading"] == "Sale or delivery after sale of unregistered securities"
    assert a["text"].startswith("Unless a registration statement is in effect as to a security")
    assert d["uscode:15-USC-77e(a)(1)"]["path"] == ["77e", "(a)", "(1)"]


def test_uscode_refs_and_markers(sa5, sa17):
    d, _ = sa5
    lim = d["uscode:15-USC-77e(d)"]
    assert {"ecfr:17-CFR-230.144A", "ecfr:17-CFR-230.501(a)", "uscode:15-USC-77e(b)(2)"} <= set(
        lim["refs"]
    )
    assert markers(lim, "notwithstanding")
    assert markers(lim, "subject_to")[0]["refs"] == ["uscode:15-USC-77e(b)(2)"]
    (nw,) = markers(d["uscode:15-USC-77e(e)"], "notwithstanding")
    assert nw["refs"] == ["uscode:15-USC-77c", "uscode:15-USC-77d"]
    # editorial notes and footnote call-outs are not statutory text
    b = sa17["uscode:15-USC-77q(b)"]
    assert b["text"].endswith("of such consideration and the amount thereof.")
    assert "78c(a)(78) of this title" in sa17["uscode:15-USC-77q(a)"]["text"]
    assert not any("Amendments" in p["text"] for p in sa17.values())
    assert markers(sa17["uscode:15-USC-77q(c)"], "exemption")[0]["refs"] == ["uscode:15-USC-77c"]


def test_uscode_parse_doc():
    assert uscode.parse_doc("15 U.S.C. 77q") == ("15", "77q")
    assert uscode.parse_doc("15 USC 78c") == ("15", "78c")
    with pytest.raises(ValueError):
        uscode.parse_doc("17 CFR 230.144")
