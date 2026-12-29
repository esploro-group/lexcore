"""The weekly Lean RC canary: selector behavior and workflow safety constraints."""

import importlib.util
import json
import re

import yaml

from .conftest import REPO

spec = importlib.util.spec_from_file_location("lean_rc", REPO / "scripts/lean_rc.py")
lean_rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lean_rc)

WORKFLOW = REPO / ".github/workflows/lean-rc.yml"


def release(tag, prerelease=True):
    return {"tagName": tag, "isPrerelease": prerelease}


def test_newest_rc_uses_numeric_order_and_only_prereleases():
    releases = [
        release("v4.38.0-rc2"),
        release("v4.38.0-rc10"),
        release("v4.38.0-rc9"),
        release("v4.38.0"),
        release("v4.39.0-rc1", prerelease=False),
        release("nightly-2026-12-28"),
    ]
    assert lean_rc.newest_rc(releases, "leanprover/lean4:v4.37.1\n") == "v4.38.0-rc10"


def test_newest_rc_requires_a_version_newer_than_the_stable_base():
    assert lean_rc.newest_rc([release("v4.38.0-rc99")], "leanprover/lean4:v4.38.0") is None
    assert lean_rc.newest_rc([release("v4.37.0-rc99")], "leanprover/lean4:v4.37.1") is None
    assert lean_rc.newest_rc([release("v4.37.2-rc1")], "leanprover/lean4:v4.37.1") == (
        "v4.37.2-rc1"
    )


def test_selector_cli_prints_a_tag_or_nothing_on_a_skip(tmp_path, capsys):
    low = tmp_path / "releases.json"
    low.write_text(json.dumps([release("v4.37.1-rc2")]), encoding="utf-8")
    toolchain = tmp_path / "lean-toolchain"
    toolchain.write_text("leanprover/lean4:v4.37.1\n", encoding="utf-8")

    assert lean_rc.main([str(low), str(toolchain)]) == 0
    assert capsys.readouterr().out == ""

    high = tmp_path / "newer.json"
    high.write_text(json.dumps([release("v4.38.0-rc1")]), encoding="utf-8")
    assert lean_rc.main([str(high), str(toolchain)]) == 0
    assert capsys.readouterr().out == "v4.38.0-rc1\n"


def test_selector_cli_rejects_an_unstable_toolchain(tmp_path, capsys):
    releases = tmp_path / "releases.json"
    releases.write_text("[]", encoding="utf-8")
    toolchain = tmp_path / "lean-toolchain"
    toolchain.write_text("leanprover/lean4:v4.38.0-rc1\n", encoding="utf-8")
    assert lean_rc.main([str(releases), str(toolchain)]) == 1
    assert "not a stable release" in capsys.readouterr().err


def load_workflow(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def triggers(workflow):
    # PyYAML resolves the YAML 1.1 key "on" to boolean True.
    return workflow.get("on", workflow.get(True))


def test_rc_workflow_is_weekly_read_only_and_outside_push_pr_gates():
    raw = WORKFLOW.read_text(encoding="utf-8")
    workflow = load_workflow(WORKFLOW)
    on = triggers(workflow)
    assert set(on) == {"schedule", "workflow_dispatch"}
    assert not {"push", "pull_request", "pull_request_target"} & set(on)
    cron = on["schedule"][0]["cron"].split()
    assert len(cron) == 5
    assert cron[0].isdigit() and cron[1].isdigit()
    assert cron[2:4] == ["*", "*"]
    assert cron[4].isdigit() and 0 <= int(cron[4]) <= 6
    assert workflow["permissions"] == {"contents": "read"}
    assert "${{ secrets." not in raw
    assert [job["name"] for job in workflow["jobs"].values()] == ["Lean RC canary"]


def test_rc_workflow_reuses_main_ci_pins_and_checksum_verified_elan():
    workflow = load_workflow(WORKFLOW)
    ci = load_workflow(REPO / ".github/workflows/ci.yml")
    job = next(iter(workflow["jobs"].values()))
    ci_job = ci["jobs"]["lean"]
    assert job["env"]["ELAN_VERSION"] == ci_job["env"]["ELAN_VERSION"]
    assert job["env"]["ELAN_SHA256"] == ci_job["env"]["ELAN_SHA256"]
    assert re.fullmatch(r"[0-9a-f]{64}", job["env"]["ELAN_SHA256"])
    uses = {step["uses"] for step in job["steps"] if "uses" in step}
    ci_uses = {step["uses"] for step in ci_job["steps"] if "uses" in step}
    assert uses <= ci_uses
    install = next(
        step
        for step in job["steps"]
        if step.get("name", "").startswith("Install elan (pinned release")
    )
    assert "sha256sum -c -" in install["run"]
    assert "/tmp/elan-init" in install["run"]
    assert not re.search(r"\|\s*(?:ba)?sh\b", install["run"])


def test_rc_workflow_skips_cleanly_and_never_writes_back():
    workflow = load_workflow(WORKFLOW)
    job = next(iter(workflow["jobs"].values()))
    steps = job["steps"]
    runs = "\n".join(step.get("run", "") for step in steps)
    forbidden_actions = (
        "git push",
        "git commit",
        "gh pr create",
        "gh issue create",
        "gh issue comment",
    )
    for forbidden in forbidden_actions:
        assert forbidden not in runs
    assert not any(step.get("continue-on-error") for step in steps)
    rc_index = next(i for i, step in enumerate(steps) if step.get("id") == "rc")
    rc = steps[rc_index]["run"]
    assert "gh release list --repo leanprover/lean4" in rc
    assert "--json tagName,isPrerelease" in rc
    assert "scripts/lean_rc.py" in rc
    assert 'echo "skip=true" >> "$GITHUB_OUTPUT"' in rc
    assert 'echo "leanprover/lean4:$tag" > lean-toolchain' in rc
    assert "--exclude-drafts" in rc
    after_rc = steps[rc_index + 1 :]
    assert all(step.get("if") == "steps.rc.outputs.skip != 'true'" for step in after_rc)
    assert runs.count("> lean-toolchain") == 1


def test_read_only_gh_token_is_scoped_to_the_release_lookup_step_only():
    workflow = load_workflow(WORKFLOW)
    job = next(iter(workflow["jobs"].values()))
    steps = job["steps"]
    assert "GH_TOKEN" not in job["env"]
    rc_index = next(i for i, step in enumerate(steps) if step.get("id") == "rc")
    for index, step in enumerate(steps):
        token = step.get("env", {}).get("GH_TOKEN")
        if index == rc_index:
            assert token == "${{ github.token }}"
        else:
            assert token is None
    assert sum("gh release list" in step.get("run", "") for step in steps) == 1
