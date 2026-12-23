import json
import shutil

from lexcore.cli import main

from .conftest import CORPUS


def test_verify(capsys):
    assert main(["verify"]) == 0
    assert capsys.readouterr().out.startswith("OK:")


def test_list_and_stale(capsys):
    assert main(["list", "--json"]) == 0
    docs = json.loads(capsys.readouterr().out)
    assert {d["source"] for d in docs} >= {"legislation-uk", "ecfr", "eurlex"}
    assert main(["list", "--stale", "--days", "36500"]) == 0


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


def test_guide(capsys):
    assert main(["guide", "--json"]) == 0
    g = json.loads(capsys.readouterr().out)
    assert g["guide_version"] == 1 and {c["name"] for c in g["commands"]} >= {
        "verify",
        "list",
        "show",
        "fetch",
    }


def test_fetch_needs_a_doc(capsys):
    assert main(["fetch"]) == 2
