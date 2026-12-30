"""Part-level eCFR appendices, using synthetic version history and bulk XML."""

import json
from datetime import date
from types import SimpleNamespace

import pytest

pytest.importorskip("lxml")

from lexcore.hashing import child_ids
from lexcore.ingest.sources import ecfr

DOC = "17 CFR Part 38 Appendix C"
ROOT = "ecfr:17-CFR-38-appC"
VERSION = {
    "title": "17",
    "part": "38",
    "type": "appendix",
    "identifier": "Appendix C to Part 38",
    "date": "2020-03-01",
}
APPENDIX = """<DIV9 TYPE="APPENDIX" N="Appendix C">
  <HEAD>Sample colours</HEAD>
  <P>(a) <I>Palette.</I> Red.</P>
  <P>(b)(1) See paragraph (a) and § 38.150.</P>
  <P>(c)(4)(i)(A) Blue.</P>
  <P>(d)(1) Shades:</P>
  <P>Red</P><P>Orange</P><P>Yellow</P><P>Green</P><P>Blue</P><P>Indigo</P><P>Violet</P>
  <P>(2) Green.</P>
  <CITA>Source note</CITA>
</DIV9>"""


@pytest.fixture
def fetcher(monkeypatch):
    monkeypatch.setattr(ecfr, "_BULK_CACHE", {})
    data = SimpleNamespace(versions=[VERSION], appendix=APPENDIX)

    def get(url, *, accept):
        if url == "https://www.ecfr.gov/api/versioner/v1/versions/title-17.json?part=38":
            body = json.dumps({"content_versions": data.versions})
        else:
            assert url == ecfr.BULK_URL.format(title="17")
            body = f"""<DIV1>
              <DIV5 TYPE="PART" N="37">{APPENDIX.replace("Red.", "Yellow.")}</DIV5>
              <DIV5 TYPE="PART" N="38">
                <DIV6 TYPE="SUBPART" N="B">{APPENDIX}</DIV6>
                {data.appendix}
              </DIV5>
            </DIV1>"""
        return SimpleNamespace(content=body.encode(), final_url=url, retrieved_at="2026-01-01")

    data.get = get
    data.robots_allows = lambda url: False
    return data


def test_appendix_hierarchy_and_references(fetcher):
    fetcher.versions.extend(
        [
            dict(VERSION, substantive=False),
            dict(VERSION, type="part", identifier="38", date="2024-01-01"),
            dict(VERSION, identifier="Appendix B to Part 38", date="2025-01-01"),
        ]
    )
    rows, meta = ecfr.ingest(DOC, fetcher=fetcher)
    assert meta.doc == DOC
    assert meta.as_of == VERSION["date"]
    by_id = {p["id"]: p for p in rows}
    assert by_id[ROOT]["heading"] == "Sample colours"
    assert by_id[ROOT + "(a)"]["heading"] == "Palette"
    assert by_id[ROOT + "(a)"]["text"] == "Red."
    assert by_id[ROOT + "(b)(1)"]["refs"] == [ROOT + "(a)", "ecfr:17-CFR-38.150"]
    children = child_ids((p["id"], p["path"]) for p in rows)
    assert children[ROOT] == [ROOT + label for label in ("(a)", "(b)", "(c)", "(d)")]
    assert children[ROOT + "(b)"] == [ROOT + "(b)(1)"]
    assert children[ROOT + "(c)(4)(i)"] == [ROOT + "(c)(4)(i)(A)"]
    assert children[ROOT + "(d)(1)"] == []
    assert by_id[ROOT + "(d)(1)"]["text"] == "Shades: Red Orange Yellow Green Blue Indigo Violet"
    assert by_id[ROOT + "(d)(2)"]["text"] == "Green."
    assert all("Source note" not in p["text"] for p in rows)


@pytest.mark.parametrize("doc", ["Appendix C", "17 CFR Appendix C"])
def test_appendix_requires_part(doc, fetcher):
    with pytest.raises(ValueError, match="Part"):
        ecfr.ingest(doc, fetcher=fetcher)


@pytest.mark.parametrize("xml", ["", APPENDIX * 2])
def test_appendix_requires_one_direct_match(xml, fetcher):
    fetcher.appendix = xml
    with pytest.raises(LookupError, match="Appendix C"):
        ecfr.ingest(DOC, fetcher=fetcher)


def test_appendix_requires_own_version(fetcher):
    fetcher.versions = [
        dict(VERSION, type="part", identifier="38"),
        dict(VERSION, part="37"),
        dict(VERSION, type="section"),
        dict(VERSION, title="12"),
    ]
    with pytest.raises(LookupError, match="Appendix C"):
        ecfr.ingest(DOC, fetcher=fetcher)


def test_undated_appendix_does_not_use_the_part_date(fetcher):
    fetcher.versions = [dict(VERSION, date=None), dict(VERSION, type="part", identifier="38")]
    with pytest.raises(LookupError, match="Appendix C"):
        ecfr.ingest(DOC, fetcher=fetcher)


def test_removed_appendix_does_not_reuse_earlier_date(fetcher):
    fetcher.versions.append(dict(VERSION, date="2021-01-01", removed=True))
    with pytest.raises(LookupError, match="Appendix C"):
        ecfr.ingest(DOC, fetcher=fetcher)


def test_bulk_xml_cannot_supply_a_historical_appendix(fetcher):
    fetcher.versions.append(dict(VERSION, date="2021-01-01"))
    with pytest.raises(LookupError, match="Appendix C"):
        ecfr.ingest(DOC, as_of=date(2020, 6, 1), fetcher=fetcher)


def test_image_only_appendix_is_not_an_empty_pin(fetcher):
    fetcher.appendix = '<DIV9 TYPE="APPENDIX" N="Appendix C"><HEAD>Form</HEAD><img/></DIV9>'
    with pytest.raises(LookupError, match="Appendix C"):
        ecfr.ingest(DOC, fetcher=fetcher)
