"""The root Lake package stays core-only (issue #58).

Every downstream project inherits the root package's runtime requirements. Mathlib and
Batteries belong in nested tooling packages, never in ``lakefile.toml``.
"""

import re
from pathlib import Path

import pytest

from .conftest import REPO

_REQUIRE_TABLE = re.compile(
    r"^[ \t]*\[\[[ \t]*(?:require|\"require\"|'require')[ \t]*\]\][ \t]*(?:#.*)?$",
    flags=re.M,
)


def require_table_lines(text):
    """Line numbers of TOML ``[[require]]`` tables in a root Lakefile."""
    return [text.count("\n", 0, match.start()) + 1 for match in _REQUIRE_TABLE.finditer(text)]


def root_require_table_lines(root):
    """Line numbers of runtime requirements declared by the root Lakefile only."""
    return require_table_lines((Path(root) / "lakefile.toml").read_text(encoding="utf-8"))


def test_root_lakefile_has_no_runtime_dependencies():
    lines = root_require_table_lines(REPO)
    assert not lines, (
        "lexcore's root Lake package must stay core-only (ADR 0001, issue #58); "
        f"found [[require]] in lakefile.toml at line(s) {lines}. "
        "Put tooling-only dependencies in a nested package such as docbuild/ or lint/."
    )


@pytest.mark.parametrize(
    "text, expected",
    [
        ("name = 'lexcore'\n", []),
        ("[[require]]\nname = 'mathlib'\n", [1]),
        ("  [[ require ]]  # tooling only\n", [1]),
        ('[["require"]]\nname = "batteries"\n', [1]),
        ("[['require']]\nname = 'batteries'\n", [1]),
        ("# [[require]]\nname = 'lexcore'\n", []),
    ],
)
def test_guard_recognizes_root_require_tables(text, expected):
    assert require_table_lines(text) == expected


def test_nested_tooling_require_tables_are_exempt(tmp_path):
    (tmp_path / "lakefile.toml").write_text("name = 'lexcore'\n", encoding="utf-8")
    nested = tmp_path / "docbuild"
    nested.mkdir()
    (nested / "lakefile.toml").write_text(
        "name = 'docbuild'\n\n[[require]]\nname = 'doc-gen4'\n\n[[require]]\nname = 'lexcore'\n",
        encoding="utf-8",
    )

    assert root_require_table_lines(tmp_path) == []

    repository_nested = REPO / "docbuild" / "lakefile.toml"
    assert require_table_lines(repository_nested.read_text(encoding="utf-8"))
