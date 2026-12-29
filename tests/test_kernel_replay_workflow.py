"""Guard the independent Lean kernel-replay CI job and its fail-closed status check."""

import re

import yaml

from .conftest import REPO

CI = REPO / ".github/workflows/ci.yml"
DEPENDABOT = REPO / ".github/dependabot.yml"


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def truthy(value):
    return value is True or str(value).lower() == "true"


def falsy(value):
    return value is False or str(value).lower() == "false"


def replay_job():
    workflow = load_yaml(CI)
    assert workflow["permissions"] == {"contents": "read"}
    return workflow, workflow["jobs"]["kernel-replay"]


def test_kernel_replay_job_uses_pinned_lean_action_and_requested_inputs():
    _, job = replay_job()
    assert job["name"] == "kernel replay (lean-action: --wfail, axiom audit, leanchecker, nanoda)"
    uses = [step["uses"] for step in job["steps"] if "uses" in step]
    assert uses == ["actions/checkout@v4", "leanprover/lean-action@v1"]
    assert all(re.fullmatch(r"[^@]+@v\d+", action) for action in uses)
    action = next(step for step in job["steps"] if step.get("uses") == "leanprover/lean-action@v1")
    with_ = action["with"]
    assert falsy(with_["auto-config"])
    assert truthy(with_["build"])
    assert with_["build-args"] == "--wfail"
    assert falsy(with_["test"])
    assert falsy(with_["lint"])
    assert truthy(with_["axiom-audit"])
    assert with_["axiom-audit-allow"] == "propext,Quot.sound"
    assert with_["axiom-audit-root"] == "Lexcore"
    assert truthy(with_["leanchecker"])
    assert truthy(with_["nanoda"])
    assert falsy(with_["nanoda-allow-sorry"])
    assert falsy(with_["use-mathlib-cache"])
    assert not action.get("continue-on-error")


def test_nanoda_must_report_success_or_the_job_fails():
    _, job = replay_job()
    action_index = next(
        i for i, step in enumerate(job["steps"]) if step.get("uses") == "leanprover/lean-action@v1"
    )
    guard = job["steps"][action_index + 1]
    assert guard["name"] == "Fail if nanoda did not check the environment"
    assert guard["env"]["NANODA_STATUS"] == "${{ steps.lean-action.outputs.nanoda-status }}"
    assert 'if [ "$NANODA_STATUS" != "SUCCESS" ]; then' in guard["run"]
    assert "exit 1" in guard["run"]
    assert guard.get("if") is None
    assert not guard.get("continue-on-error")


def test_kernel_replay_job_is_read_only_without_secrets_or_runner_relaxation():
    raw = CI.read_text(encoding="utf-8")
    assert "${{ secrets." not in raw
    assert "kernel.apparmor" not in raw.lower()
    assert "sysctl" not in raw.lower()
    _, job = replay_job()
    assert job["runs-on"] == "ubuntu-latest"


def test_dependabot_tracks_pinned_github_actions_weekly():
    config = load_yaml(DEPENDABOT)
    assert config["version"] == 2
    updates = [
        update for update in config["updates"] if update["package-ecosystem"] == "github-actions"
    ]
    assert len(updates) == 1
    assert updates[0]["directory"] == "/"
    assert updates[0]["schedule"]["interval"] == "weekly"
