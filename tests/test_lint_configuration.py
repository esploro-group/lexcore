"""Guard the nested Batteries lint package and the scoped core missingDocs policy."""

import json
import re

import yaml

from .conftest import REPO

LEGACY_DOC_MODULES = {
    "Lexcore/AU/CorpAct/S911A.lean",
    "Lexcore/CA/BankAct/S413.lean",
    "Lexcore/Core.lean",
    "Lexcore/EU/AIAct/Art6.lean",
    "Lexcore/EU/MiCA/Art16.lean",
    "Lexcore/EU/MiCA/Art59.lean",
    "Lexcore/EU/MiCA/Art67.lean",
    "Lexcore/EU/MiCA/TitleVI.lean",
    "Lexcore/HK/SFO/S114.lean",
    "Lexcore/JP/FIEA/Art29.lean",
    "Lexcore/Lits.lean",
    "Lexcore/Observation.lean",
    "Lexcore/Provision.lean",
    "Lexcore/UK/FPO/Investors.lean",
    "Lexcore/UK/FSMA/S21.lean",
    "Lexcore/US/CFR17/Rule144.lean",
    "Lexcore/US/CFR17/Rule144Conditions.lean",
    "Lexcore/US/CFR17/Rule15c3_5.lean",
    "Lexcore/US/CFR17/Rule504.lean",
}


def load_workflow():
    return yaml.safe_load((REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8"))


def test_missing_docs_is_enabled_with_only_the_legacy_exemptions():
    root = (REPO / "lakefile.toml").read_text(encoding="utf-8")
    assert "[leanOptions]" in root
    assert re.search(r"^linter\.missingDocs = true$", root, re.M)
    opt_outs = {
        path.relative_to(REPO).as_posix()
        for path in (REPO / "Lexcore").rglob("*.lean")
        if re.search(
            r"^set_option linter\.missingDocs false$",
            path.read_text(encoding="utf-8"),
            re.M,
        )
    }
    assert opt_outs == LEGACY_DOC_MODULES


def test_nested_lint_package_pins_batteries_and_lexcore_by_path():
    lakefile = (REPO / "lint/lakefile.toml").read_text(encoding="utf-8")
    assert 'name = "lint"' in lakefile
    assert 'packagesDir = "../.lake/packages"' in lakefile
    assert 'lintDriver = "batteries/runLinter"' in lakefile
    assert 'lintDriverArgs = ["Lexcore"]' in lakefile
    assert '[[require]]\nname = "lexcore"\npath = "../"' in lakefile
    assert (
        '[[require]]\nscope = "leanprover-community"\nname = "batteries"\nrev = "v4.37.0"'
        in lakefile
    )
    assert (REPO / "lint/lean-toolchain").read_text(encoding="utf-8") == (
        REPO / "lean-toolchain"
    ).read_text(encoding="utf-8")

    manifest = json.loads((REPO / "lint/lake-manifest.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "lint"
    assert manifest["packagesDir"] == "../.lake/packages"
    packages = {package["name"]: package for package in manifest["packages"]}
    assert packages["batteries"]["inputRev"] == "v4.37.0"
    assert re.fullmatch(r"[0-9a-f]{40}", packages["batteries"]["rev"])
    assert packages["lexcore"]["type"] == "path"
    assert packages["lexcore"]["dir"] == "../"


def test_nolints_is_a_bounded_legacy_docblame_baseline():
    nolints = json.loads((REPO / "lint/scripts/nolints.json").read_text(encoding="utf-8"))
    assert isinstance(nolints, list)
    assert len(nolints) <= 401
    assert len(nolints) == len({tuple(item) for item in nolints})
    for linter, declaration in nolints:
        assert linter == "docBlame"
        assert declaration.startswith("Lexcore.")


def test_ci_runs_the_nested_lint_package_with_pinned_lean_action():
    workflow = load_workflow()
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["lint"]
    assert job["name"] == "lint (Batteries environment linters)"
    uses = [step["uses"] for step in job["steps"] if "uses" in step]
    assert uses == ["actions/checkout@v4", "leanprover/lean-action@v1"]
    action = next(step for step in job["steps"] if step["uses"] == "leanprover/lean-action@v1")
    assert not action.get("continue-on-error")
    with_ = action["with"]
    assert with_["auto-config"] is False
    assert with_["build"] is True
    assert with_["build-args"] == "Lexcore"
    assert with_["test"] is False
    assert with_["lint"] is True
    assert with_["use-mathlib-cache"] is False
    assert with_["lake-package-directory"] == "lint"
    raw = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "${{ secrets." not in raw
