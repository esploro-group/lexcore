"""The drift workflow's issue script, in dry-run mode (no GitHub calls)."""

import importlib.util
import json

from lexcore import drift

from .conftest import REPO
from .test_drift import amended, entry

spec = importlib.util.spec_from_file_location("drift_issues", REPO / "scripts/drift_issues.py")
drift_issues = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drift_issues)


def test_dry_run_reports_drift_and_check_by_hand(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    pinned, fresh = amended()
    d = drift.compare(entry(), pinned, fresh)
    blocked = drift.DocDrift(
        "eurlex/32023R1114.jsonl", "eurlex", "32023R1114", "check_by_hand", "HTTP 429 for x"
    )
    ok = drift.DocDrift("ecfr/17-CFR-230.144.jsonl", "ecfr", "17 CFR 230.144", "unchanged")
    f = tmp_path / "drift.json"
    f.write_text(json.dumps([x.as_dict() for x in (d, blocked, ok)]))

    def no_gh(*a, **k):
        raise AssertionError("dry run must not call gh")

    monkeypatch.setattr(drift_issues, "gh", no_gh)
    assert drift_issues.main([str(f), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "would open or update an issue labelled source-drift" in out
    assert "would open or update an issue labelled source-check" in out
    assert "uk.fsma.s21.territorial-limit" in out  # the observation resting on s21(3)
    assert "not** evidence of drift" in out and "HTTP 429" in out
    assert "| `ecfr/17-CFR-230.144.jsonl` | unchanged |" in out


def test_upsert_updates_the_existing_issue(monkeypatch):
    calls = []

    def fake_gh(*args, input=None):
        calls.append(args)
        if args[:2] == ("issue", "list"):
            return json.dumps([{"number": 7, "title": "t", "body": "x <!-- m --> y"}])
        return ""

    monkeypatch.setattr(drift_issues, "gh", fake_gh)
    msg = drift_issues.upsert("o/r", "source-drift", "<!-- m -->", "T", "B", dry=False)
    assert msg.startswith("updated #7")
    assert not any(c[:2] == ("issue", "create") for c in calls)


def _issue_for(doc, number=7):
    marker = drift.issue_marker(doc)
    return {"number": number, "title": "t", "body": f"x {marker} y"}


def test_close_resolved_closes_unchanged_only(monkeypatch):
    unchanged = drift.DocDrift("a/b.jsonl", "a", "b", "unchanged")
    not_checked = drift.DocDrift("c/d.jsonl", "c", "d", "error", "fetch failed")
    still = drift.DocDrift("e/f.jsonl", "e", "f", "drift")
    calls = []

    def fake_gh(*args, input=None):
        calls.append(args)
        if args[:2] == ("issue", "list"):
            return json.dumps(
                [_issue_for(unchanged, 7), _issue_for(not_checked, 8), _issue_for(still, 9)]
            )
        return ""

    monkeypatch.setattr(drift_issues, "gh", fake_gh)
    actions = drift_issues.close_resolved(
        "o/r", [unchanged, not_checked, still], "https://example.com/run/1", dry=False
    )
    assert actions == ["closed #7: a/b.jsonl unchanged again"]
    assert ("issue", "comment", "7", "-R", "o/r", "--body", calls[1][-1]) in calls
    assert "identical to its pinned hash" in calls[1][-1]
    assert "https://example.com/run/1" in calls[1][-1]
    assert ("issue", "close", "7", "-R", "o/r") in calls
    assert not any("8" in c or "9" in c for c in calls[1:])


def test_close_resolved_dry_run_prints_without_gh(monkeypatch):
    unchanged = drift.DocDrift("a/b.jsonl", "a", "b", "unchanged")

    def no_gh(*a, **k):
        raise AssertionError("dry run must not call gh")

    monkeypatch.setattr(drift_issues, "gh", no_gh)
    actions = drift_issues.close_resolved("o/r", [unchanged], "", dry=True)
    assert actions and "would comment on and close" in actions[0]
    assert "a/b.jsonl" in actions[0]


def test_close_check_issue_closes_marker_issue(monkeypatch):
    calls = []

    def fake_gh(*args, input=None):
        calls.append(args)
        if args[:2] == ("issue", "list"):
            body = f"x {drift_issues.CHECK_MARKER} y"
            return json.dumps(
                [
                    {"number": 11, "title": "t", "body": "no marker"},
                    {"number": 12, "title": "t", "body": body},
                ]
            )
        return ""

    monkeypatch.setattr(drift_issues, "gh", fake_gh)
    actions = drift_issues.close_check_issue("o/r", "https://example.com/run/2", dry=False)
    assert actions == ["closed #12: every source answered again"]
    assert "reached every source again" in calls[1][-1]
    assert "https://example.com/run/2" in calls[1][-1]
    assert ("issue", "close", "12", "-R", "o/r") in calls
    assert not any("11" in c for c in calls[1:])


def test_close_check_issue_dry_run_prints_without_gh(monkeypatch):
    def no_gh(*a, **k):
        raise AssertionError("dry run must not call gh")

    monkeypatch.setattr(drift_issues, "gh", no_gh)
    actions = drift_issues.close_check_issue("o/r", "", dry=True)
    assert actions and "would comment on and close the source-check issue" in actions[0]


def test_main_updates_check_issue_instead_of_closing_when_blocked(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    blocked = drift.DocDrift("a/b.jsonl", "a", "b", "check_by_hand", "HTTP 429")
    f = tmp_path / "drift.json"
    f.write_text(json.dumps([blocked.as_dict()]))
    calls = []

    def fake_gh(*args, input=None):
        calls.append(args)
        if args[:2] == ("issue", "list"):
            body = f"x {drift_issues.CHECK_MARKER} y"
            return json.dumps([{"number": 12, "title": "t", "body": body}])
        return ""

    monkeypatch.setattr(drift_issues, "gh", fake_gh)
    assert drift_issues.main([str(f), "--repo", "o/r"]) == 0
    assert any(c[:2] == ("issue", "edit") for c in calls)
    assert not any(c[:2] == ("issue", "close") for c in calls)
