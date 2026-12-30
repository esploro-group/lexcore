"""`lexcore eval`: the shared evaluator on a JSON facts file. Needs `lake build`."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from lexcore.cli import main

from .conftest import REPO

LAKE = shutil.which("lake")
MODULE = "Lexcore.EU.MiFID2.Art16_7"
EXAMPLE = REPO / "docs/integrations/mifid2-art16-7.example.json"

pytestmark = pytest.mark.skipif(
    LAKE is None or not (REPO / ".lake/build/lib/lean/Lexcore/Eval.olean").is_file(),
    reason="needs lake on PATH and a built library (lake build)",
)


def _eval(capsys, *args: str) -> tuple[int, str, str]:
    code = main(["eval", *args])
    out = capsys.readouterr()
    return code, out.out, out.err


def test_eval_matches_the_module_evaluator(capsys):
    """The MiFID II example gives the same report through `lexcore eval` and the module script."""
    code, out, err = _eval(capsys, MODULE, "--facts", str(EXAMPLE))
    assert code == 0, err
    report = json.loads(out)
    assert report["pack"] == "eu-mifid2-art16-7"
    assert report["verdict"] == "compliant"
    assert report["unknown_facts"] == []
    assert [r["fires"] for r in report["rules"]] == ["no"] * 7

    script = subprocess.run(
        [LAKE, "env", "lean", "--run", "scripts/EvalMiFID2Art16_7.lean", "--json", str(EXAMPLE)],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert script.returncode == 0, script.stderr
    assert json.loads(script.stdout) == report


def test_eval_exit_codes_and_text(capsys, tmp_path):
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    facts = tmp_path / "facts.json"

    facts.write_text(json.dumps(dict(example, **{"retention.base_years": 3})), encoding="utf-8")
    code, out, _ = _eval(capsys, MODULE, "--facts", str(facts))
    assert code == 1
    report = json.loads(out)
    assert report["verdict"] == "violation"
    assert {"id": "eu.mifid2.art16_7.retention", "fires": "yes"} in report["rules"]

    escalated = dict(example)
    del escalated["retention.base_years"]
    facts.write_text(json.dumps(escalated), encoding="utf-8")
    code, out, _ = _eval(capsys, MODULE, "--facts", str(facts))
    assert code == 3
    report = json.loads(out)
    assert report["verdict"] == "escalate"
    assert report["unknown_facts"] == ["retention.base_years"]

    code, out, _ = _eval(capsys, MODULE, "--facts", str(EXAMPLE), "--text")
    assert code == 0
    assert out.splitlines()[:2] == ["pack: eu-mifid2-art16-7", "verdict: compliant"]

    # a UTF-8 BOM and a null fact are both accepted; null stays unknown
    bom = dict(example, **{"retention.base_years": None})
    facts.write_text("\ufeff" + json.dumps(bom), encoding="utf-8")
    code, out, _ = _eval(capsys, MODULE, "--facts", str(facts))
    assert code == 3
    assert json.loads(out)["unknown_facts"] == ["retention.base_years"]


def test_eval_rejects_bad_input(capsys, tmp_path):
    facts = tmp_path / "facts.json"

    facts.write_text(json.dumps({"not_a_fact": True}), encoding="utf-8")
    code, _, err = _eval(capsys, MODULE, "--facts", str(facts))
    assert code == 2
    assert "unknown fact key" in err

    code, _, err = _eval(capsys, MODULE, "--facts", str(tmp_path / "missing.json"))
    assert code == 2
    assert "cannot read" in err

    code, _, err = _eval(capsys, "Lexcore.Nope.Module", "--facts", str(EXAMPLE))
    assert code == 2
    assert "not in index/registry.json" in err
