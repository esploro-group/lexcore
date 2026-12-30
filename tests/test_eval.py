"""`lexcore eval`: a pack's verdict on a JSON facts file. Needs `lake build`."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from lexcore.cli import main

from .conftest import REPO

LAKE = shutil.which("lake") or str(Path.home() / ".elan" / "bin" / "lake")
MODULE = "Lexcore.EU.MiFID2.Art16_7"

pytestmark = pytest.mark.skipif(
    not Path(LAKE).is_file() or not (REPO / ".lake/build/lib/lean/Lexcore/Eval.olean").is_file(),
    reason="needs lake and a built library (lake build)",
)

CLEAN = {
    "firm.is_investment_firm": True,
    "communication.is_telephone_or_electronic": True,
    "communication.relates_to_covered_service": True,
    "communication.intended_to_result": False,
    "communication.on_firm_equipment": True,
    "communication.recorded": True,
    "firm.all_reasonable_steps_to_record": False,
    "firm.clients_notified": True,
    "firm.telephone_service_provided": False,
    "service.relates_to_client_orders": False,
    "client.notified_in_advance": True,
    "order.through_other_channel": True,
    "communication.in_durable_medium": True,
    "communication.on_private_equipment": False,
    "firm.able_to_record_or_copy_private_equipment": False,
    "firm.all_reasonable_steps_to_prevent": False,
    "client.requested_records": False,
    "firm.provided_records_on_request": False,
    "authority.requested_extension": False,
    "record.needed": False,
    "record.deletion_suspended": False,
    "record.retention_months_kept": 60,
}


def _facts(tmp_path: Path, facts: dict) -> str:
    path = tmp_path / "facts.json"
    path.write_text(json.dumps(facts), encoding="utf-8")
    return str(path)


def test_eval_compliant_violation_escalate(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(REPO)
    assert main(["eval", MODULE, "--facts", _facts(tmp_path, CLEAN)]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "findings": [],
        "unapproved": [],
        "verdict": "compliant",
    }

    unrecorded = dict(CLEAN, **{"communication.recorded": False})
    assert main(["eval", MODULE, "--facts", _facts(tmp_path, unrecorded)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["verdict"] == "violation"
    assert out["findings"] == [{"kind": "violation", "rule": "eu.mifid2.art16.7.recording"}]

    short = dict(CLEAN, **{"record.retention_months_kept": 59})
    assert main(["eval", MODULE, "--facts", _facts(tmp_path, short)]) == 0
    assert json.loads(capsys.readouterr().out)["findings"] == [
        {"kind": "violation", "rule": "eu.mifid2.art16.7.retention"}
    ]

    partial = {"firm.is_investment_firm": True}
    assert main(["eval", MODULE, "--facts", _facts(tmp_path, partial)]) == 0
    assert json.loads(capsys.readouterr().out)["verdict"] == "escalate"


def test_eval_rejects_unknown_fact_and_unknown_module(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(REPO)
    assert main(["eval", MODULE, "--facts", _facts(tmp_path, {"nope": True})]) == 2
    assert "unknown fact: nope" in capsys.readouterr().err

    assert main(["eval", "Lexcore.Nope.Module", "--facts", _facts(tmp_path, {})]) == 1
    assert "not a formalisation" in capsys.readouterr().err
