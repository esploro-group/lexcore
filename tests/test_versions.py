"""The Lake package, Python package, agent plugin and citation carry one version.

Reservoir reads ``v<version>`` tags as releases of the Lake package, so a release must not ship
with mismatched numbers. On a tag push in CI, the tag must also be ``"v" + version``.
"""

import json
import os
import re

import pytest
import yaml

from lexcore import __version__

from .conftest import REPO


def toml_version(rel):
    # A regex rather than tomllib: CI also runs Python 3.10, which has no tomllib.
    text = (REPO / rel).read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, flags=re.M)
    assert m, f"{rel} has no top-level version"
    return m.group(1)


def versions():
    plugin = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    citation = yaml.safe_load((REPO / "CITATION.cff").read_text(encoding="utf-8"))
    return {
        "lakefile.toml": toml_version("lakefile.toml"),
        "pyproject.toml": toml_version("pyproject.toml"),
        "src/lexcore/__init__.py (__version__)": __version__,
        ".claude-plugin/plugin.json": plugin.get("version"),
        "CITATION.cff": citation.get("version"),
    }


def test_versions_match():
    v = versions()
    assert len(set(v.values())) == 1, "versions differ: " + ", ".join(
        f"{k} = {val!r}" for k, val in v.items()
    )


@pytest.mark.skipif(os.environ.get("GITHUB_REF_TYPE") != "tag", reason="only on a tag push in CI")
def test_tag_matches_version():
    tag = os.environ.get("GITHUB_REF_NAME", "")
    if not re.match(r"v\d", tag):
        pytest.skip(f"{tag!r} is not a release tag")
    want = "v" + versions()["lakefile.toml"]
    assert tag == want, f"tag {tag} does not match lakefile.toml version ({want})"
