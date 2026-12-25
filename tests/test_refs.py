import io
import json
import re
from types import SimpleNamespace

import pytest

from lexcore import refs, registry
from lexcore.cli import main
from lexcore.mcp import Server

from .conftest import CORPUS

ROOT = CORPUS.parent
ID = "eurlex:32024R1689:art12(1)"
SHA = registry.load_corpus(CORPUS).get(ID).sha256
OK = {"id": ID, "sha256": SHA}
CHANGED = {"id": ID, "sha256": "0" * 64}
UNKNOWN = {"id": "eurlex:32024R1689:art999", "sha256": SHA}


def run(tmp_path, text, *flags):
    f = tmp_path / "refs.jsonl"
    f.write_text(text, encoding="utf-8")
    return main(["--corpus", str(CORPUS), "verify-ref", str(f), *flags])


@pytest.mark.parametrize(
    ("ref", "status", "code"), [(OK, "ok", 0), (CHANGED, "changed", 1), (UNKNOWN, "unknown", 1)]
)
def test_each_status(tmp_path, capsys, ref, status, code):
    assert run(tmp_path, json.dumps(ref, indent=2)) == code
    assert capsys.readouterr().out.split()[:2] == [status, ref["id"]]
    assert run(tmp_path, json.dumps(ref), "--json") == code
    out = json.loads(capsys.readouterr().out)
    assert out[status] == 1
    assert [r["status"] for r in out["references"]] == [status]


def test_json_lines_report_every_reference(tmp_path, capsys):
    lines = "\n\n".join(json.dumps(r) for r in (OK, CHANGED, UNKNOWN)) + "\n"
    assert run(tmp_path, lines, "--json") == 1
    out = json.loads(capsys.readouterr().out)
    assert [r["status"] for r in out["references"]] == ["ok", "changed", "unknown"]
    assert [r["corpus_sha256"] for r in out["references"]] == [SHA, SHA, None]


def test_reads_stdin(monkeypatch, capsys):
    stdin = SimpleNamespace(buffer=io.BytesIO(json.dumps(OK).encode()))
    monkeypatch.setattr("sys.stdin", stdin)
    assert main(["--corpus", str(CORPUS), "verify-ref", "-"]) == 0


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "no references"),
        (json.dumps(OK) + "\n{oops\n", ":2: invalid JSON"),
        (json.dumps([OK]), "must be a JSON object"),
        (json.dumps({"sha256": SHA}), "id must be"),
        (json.dumps({"id": ID}), "sha256 must be"),
        (json.dumps({"id": ID, "sha256": SHA.upper()}), "sha256 must be"),
        (json.dumps({**OK, "schema": "lexcore-ref/2"}), "expected 'lexcore-ref/1'"),
    ],
)
def test_invalid_input_exits_2(tmp_path, capsys, text, message):
    assert run(tmp_path, text) == 2
    assert message in capsys.readouterr().err


def test_missing_file_exits_2(tmp_path):
    assert main(["--corpus", str(CORPUS), "verify-ref", str(tmp_path / "none.json")]) == 2


def test_schema_file_matches_the_code():
    schema = json.loads((ROOT / "schemas" / "lexcore-ref-1.json").read_text(encoding="utf-8"))
    assert schema["title"] == schema["properties"]["schema"]["const"] == refs.SCHEMA
    assert schema["required"] == ["id", "sha256"]
    assert re.search(schema["properties"]["sha256"]["pattern"], SHA)


def test_mcp_tool():
    server = Server(CORPUS)
    statuses = [server.call("verify_ref", r)["status"] for r in (OK, CHANGED, UNKNOWN)]
    assert statuses == ["ok", "changed", "unknown"]
    with pytest.raises(Exception, match="64 lowercase hex"):
        server.call("verify_ref", {"id": ID, "sha256": "abc"})
