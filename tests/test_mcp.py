import io
import json

from lexcore import registry
from lexcore.lookup import Lookup
from lexcore.mcp import TOOLS, Server

from .conftest import CORPUS

S21_3 = "legislation-uk:ukpga/2000/8/section/21(3)"


def rpc(*msgs):
    out = io.StringIO()
    Server(CORPUS).serve(io.StringIO("".join(json.dumps(m) + "\n" for m in msgs)), out)
    return [json.loads(line) for line in out.getvalue().splitlines()]


def call(name, i=1, **args):
    msg = {"jsonrpc": "2.0", "id": i, "method": "tools/call"}
    msg["params"] = {"name": name, "arguments": args}
    return msg


def test_handshake_and_tools_are_read_only():
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
    init["params"] = {"protocolVersion": "2025-06-18", "capabilities": {}}
    note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    r = rpc(init, note, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert len(r) == 2  # no reply to the notification
    assert r[0]["result"]["protocolVersion"] == "2025-06-18"
    assert r[0]["result"]["serverInfo"]["name"] == "lexcore"
    tools = r[1]["result"]["tools"]
    assert {t["name"] for t in tools} == {
        "get_provision",
        "search_provisions",
        "list_observations",
        "check_marker_coverage",
        "coverage_summary",
        "drift_status",
    }
    assert all(t["annotations"]["readOnlyHint"] for t in TOOLS)


def test_get_provision_returns_verbatim_text_and_hash():
    (r,) = rpc(call("get_provision", id=S21_3))
    p = r["result"]["structuredContent"]
    assert p["sha256"] == "e45adcda6376975cbae854827e6b22a0449691a6b7b778be3aef63f28bd212d2"
    assert p["sha256_verified"] is True and p["jurisdiction"] == "gb"
    assert p["text"].startswith("In the case of a communication originating outside")
    assert any(c["module"] == "Lexcore.UK.FSMA.S21" for c in p["cited_by"])


def test_unknown_id_is_a_tool_error_with_suggestions():
    (r,) = rpc(call("get_provision", id="legislation-uk:ukpga/2000/8/section/21(9"))
    assert r["result"]["isError"] is True
    assert "section/21(9)" in r["result"]["content"][0]["text"]


def test_bad_arguments_and_unknown_tool():
    (r,) = rpc(call("get_provision", id=3))
    assert r["result"]["isError"] is True
    (r,) = rpc(call("get_provision", nope="x"))
    assert r["result"]["isError"] is True
    (r,) = rpc(call("delete_everything"))
    assert r["error"]["code"] == -32602


def test_search_observations_coverage_drift():
    r = rpc(
        call("search_provisions", 1, query="holding period", jurisdiction="us", limit=5),
        call("list_observations", 2, provision="legislation-uk:ukpga/2000/8/section/21(2)"),
        call("check_marker_coverage", 3, module="Lexcore.UK.FSMA.S21"),
        call("coverage_summary", 4),
        call("drift_status", 5, days=36500),
    )
    hits = r[0]["result"]["structuredContent"]["results"]
    assert hits and all(h["id"].startswith("ecfr:17-CFR-230.144") for h in hits)
    obs = r[1]["result"]["structuredContent"]["observations"]
    assert "uk.fsma.s21.authorised-person" in {o["id"] for o in obs}
    cov = r[2]["result"]["structuredContent"]
    assert cov["markers"] > 0 and len(cov["rows"]) == cov["markers"]
    s21_3 = [x for x in cov["rows"] if x["provision"] == S21_3]
    assert s21_3 and all(x["candidate_observations"] for x in s21_3)
    js = {j["code"]: j for j in r[3]["result"]["structuredContent"]["jurisdictions"]}
    assert "Lexcore.UK.FSMA.S21" in js["gb"]["modules"] and js["eu"]["provisions"] > 0
    drift = r[4]["result"]["structuredContent"]
    never = [d["path"] for d in drift["documents"] if not d["checked_at"]]
    assert drift["stale"] == never  # with a 100-year threshold, only never-checked documents


def test_withheld_text_is_never_returned():
    lk = Lookup(CORPUS)
    p = next(iter(lk.corpus.provisions.values()))
    p.store_text = False
    rec = lk.provision(p.id)
    assert rec["text"] is None and rec["sha256_verified"] is None
    hits = lk.search(p.id)
    assert hits and hits[0]["snippet"] is None


def test_jurisdiction_is_inferred_from_the_register_for_new_sources():
    lk = Lookup(CORPUS)
    cases = {
        "https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main/eng/acts/B.xml": "ca",
        "https://www.legislation.gov.au/C2004A00001/latest/text": "au",
        "https://elaws.e-gov.go.jp/document?lawid=1": "jp",
        "https://www.elegislation.gov.hk/hk/cap571": "hk",
        "https://eur-lex.europa.eu/eli/reg/2023/1114/oj": "eu",
    }
    for url, code in cases.items():
        assert lk.jurisdiction_of_source("not-in-the-table", url) == code, url
    assert lk.jurisdiction_of_source("not-in-the-table", "https://example.org/x") is None


def test_resources_list_read_and_unknown_uri():
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
    init["params"] = {"protocolVersion": "2025-06-18", "capabilities": {}}
    r = rpc(
        init,
        {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "resources/read",
            "params": {"uri": "lexcore://docs/FORMALISATION.md"},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "resources/read",
            "params": {"uri": "lexcore://docs/SEMANTICS.md"},
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "resources/read",
            "params": {"uri": "lexcore://observations/Lexcore.UK.FSMA.S21"},
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "resources/read",
            "params": {"uri": "lexcore://docs/DOES_NOT_EXIST.md"},
        },
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "resources/read",
            "params": {"uri": "lexcore://observations/Lexcore.NoSuchModule"},
        },
    )
    assert "resources" in r[0]["result"]["capabilities"]
    uris = {item["uri"] for item in r[1]["result"]["resources"]}
    assert "lexcore://docs/FORMALISATION.md" in uris
    assert "lexcore://docs/SEMANTICS.md" in uris
    assert "lexcore://observations/Lexcore.UK.FSMA.S21" in uris

    form = r[2]["result"]["contents"][0]
    assert form["mimeType"] == "text/markdown"
    assert form["text"] == (CORPUS.parent / "FORMALISATION.md").read_text(encoding="utf-8")

    sem = r[3]["result"]["contents"][0]
    assert sem["mimeType"] == "text/markdown"
    assert sem["text"] == (CORPUS.parent / "SEMANTICS.md").read_text(encoding="utf-8")

    obs = r[4]["result"]["contents"][0]
    assert obs["mimeType"] == "text/plain"
    assert obs["text"] == registry.render_observations(CORPUS.parent, "Lexcore.UK.FSMA.S21")

    assert r[5]["error"]["code"] == -32002
    assert r[6]["error"]["code"] == -32002
