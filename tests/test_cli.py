import argparse
import json
import re
import shutil

import pytest

from lexcore.cli import build_parser, main
from lexcore.corpus import default_corpus_dir
from lexcore.ingest.manifest import SCHEMA, load_manifest

from .conftest import CORPUS


def test_verify(capsys):
    assert main(["verify"]) == 0
    assert capsys.readouterr().out.startswith("OK:")


def test_list_and_stale(capsys):
    assert main(["list", "--json"]) == 0
    docs = json.loads(capsys.readouterr().out)
    assert {d["source"] for d in docs} >= {"legislation-uk", "ecfr", "eurlex"}
    assert main(["list", "--stale", "--days", "36500"]) == 0


@pytest.mark.parametrize(
    ("corpus_env", "explicit", "expected"),
    [
        ("environment", False, "environment"),
        (None, False, "local"),
        ("", False, "local"),
        ("environment", True, "explicit"),
    ],
)
def test_list_respects_corpus_precedence(
    tmp_path, monkeypatch, capsys, corpus_env, explicit, expected
):
    monkeypatch.chdir(tmp_path)
    for directory, doc in (
        ("corpus", "local"),
        ("environment", "environment"),
        ("explicit", "explicit"),
    ):
        root = tmp_path / directory
        root.mkdir()
        (root / "MANIFEST.json").write_text(
            json.dumps({"schema": SCHEMA, "docs": [{"source": "test", "doc": doc}]}),
            encoding="utf-8",
        )
    if corpus_env is None:
        monkeypatch.delenv("LEXCORE_CORPUS", raising=False)
    else:
        monkeypatch.setenv("LEXCORE_CORPUS", corpus_env)

    args = ["--corpus", str(tmp_path / "explicit")] if explicit else []
    assert main([*args, "list", "--json"]) == 0

    assert [doc["doc"] for doc in json.loads(capsys.readouterr().out)] == [expected]


def test_list_falls_back_to_package_corpus_without_a_local_manifest(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("LEXCORE_CORPUS", raising=False)
    (tmp_path / "corpus").mkdir()

    assert main(["list", "--json"]) == 0

    assert json.loads(capsys.readouterr().out) == load_manifest(default_corpus_dir())["docs"]


def test_show(capsys):
    pid = "legislation-uk:ukpga/2000/8/section/21(2)(a)"
    assert main(["show", pid, "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["sha256_verified"] is True and out["text"] == "A is an authorised person; or"
    assert out["lean"] == "Lexcore.Corpus.LegislationUK.Ukpga_2000_8_s21.s21_2_a"
    assert any(c["module"] == "Lexcore.UK.FSMA.S21" for c in out["cited_by"])
    assert main(["show", "no:such"]) == 1


def test_show_exits_nonzero_when_text_does_not_match_hash(tmp_path, capsys):
    corpus = tmp_path / "corpus"
    shutil.copytree(CORPUS, corpus)
    f = corpus / "legislation-uk" / "ukpga-2000-8-section-21.jsonl"
    rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if row["id"].endswith("section/21(1)"):
            row["text"] += " TAMPERED"
    f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    pid = "legislation-uk:ukpga/2000/8/section/21(1)"
    assert main(["--corpus", str(corpus), "show", pid]) == 1
    capsys.readouterr()
    assert main(["--corpus", str(corpus), "show", pid, "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["sha256_verified"] is False


def test_gen_lean_check_registry_and_observations(capsys):
    assert main(["gen-lean", "--check"]) == 0
    assert main(["registry", "--check"]) == 0
    assert main(["observations", "Lexcore.UK.FSMA.S21"]) == 0
    assert "[carve-out] uk.fsma.s21.authorised-person" in capsys.readouterr().out
    assert main(["observations", "Lexcore.UK.FSMA.S21", "--format", "markdown"]) == 0
    md = capsys.readouterr().out
    assert "### `uk.fsma.s21.authorised-person` (`carve-out`)" in md
    assert "https://www.legislation.gov.uk/" in md
    assert "**Interpretation:**" in md
    assert "**Affects:**" in md


def test_guide(capsys):
    assert main(["guide", "--json"]) == 0
    g = json.loads(capsys.readouterr().out)
    assert g["guide_version"] == 1 and {c["name"] for c in g["commands"]} >= {
        "verify",
        "list",
        "show",
        "fetch",
    }


def _option_strings(parser: argparse.ArgumentParser) -> set[str]:
    return {opt for action in parser._actions for opt in action.option_strings}


def test_guide_usage_flags_belong_to_the_right_parser():
    """Flags written before a command name are top-level options; flags after it are the
    subcommand's own, so an agent can copy every usage line as written (#127)."""
    from lexcore.guide import GUIDE

    top = build_parser()
    subparsers = next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))
    for command in GUIDE["commands"]:
        words = command["usage"].split()
        assert words[0] == "lexcore", command["usage"]
        at = words.index(command["name"])
        before = re.findall(r"--[a-z][a-z-]*", " ".join(words[1:at]))
        after = re.findall(r"--[a-z][a-z-]*", " ".join(words[at + 1 :]))
        sub = subparsers.choices[command["name"]]
        assert set(before) <= _option_strings(top), command["usage"]
        assert set(after) <= _option_strings(sub), command["usage"]


def test_guide_text_shows_the_global_corpus_option(capsys):
    assert main(["guide"]) == 0
    out = capsys.readouterr().out
    assert "Global options:" in out
    assert "--corpus DIR  Goes before the command" in out
    assert "lexcore [--corpus DIR] verify [--json]" in out


def test_guide_json_lists_global_options(capsys):
    assert main(["guide", "--json"]) == 0
    g = json.loads(capsys.readouterr().out)
    assert g["guide_version"] == 1
    assert "--corpus DIR" in g["global_options"]


def test_fetch_needs_a_doc(capsys):
    assert main(["fetch"]) == 2
