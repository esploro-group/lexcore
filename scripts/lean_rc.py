"""Select the newest Lean release candidate newer than the pinned stable toolchain.

    python scripts/lean_rc.py RELEASES.json TOOLCHAIN_FILE

``RELEASES.json`` is the output of
``gh release list --repo leanprover/lean4 --json tagName,isPrerelease``. The selected tag is
printed, or nothing when there is no newer release candidate; the caller treats the empty result
as a normal skip. Invalid input exits non-zero.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

STABLE = re.compile(r"leanprover/lean4:v(\d+)\.(\d+)\.(\d+)")
CANDIDATE = re.compile(r"v(\d+)\.(\d+)\.(\d+)-rc(\d+)")


def parse_stable(text: str) -> tuple[int, int, int]:
    match = STABLE.fullmatch(text.strip())
    if not match:
        raise ValueError(f"lean-toolchain is not a stable release: {text.strip()!r}")
    return tuple(int(part) for part in match.groups())


def newest_rc(releases: list[dict], stable: str) -> str | None:
    """Newest prerelease vX.Y.Z-rcN whose X.Y.Z is later than the stable toolchain."""
    if not isinstance(releases, list):
        raise ValueError("releases JSON must be an array")
    stable_version = parse_stable(stable)
    newest: tuple[tuple[int, int, int, int], str] | None = None
    for release in releases:
        if not isinstance(release, dict):
            raise ValueError("each release must be a JSON object")
        if release.get("isPrerelease") is not True:
            continue
        tag = release.get("tagName")
        if not isinstance(tag, str):
            continue
        match = CANDIDATE.fullmatch(tag)
        if not match:
            continue
        major, minor, patch, rc = (int(part) for part in match.groups())
        if (major, minor, patch) <= stable_version:
            continue
        key = (major, minor, patch, rc)
        if newest is None or key > newest[0]:
            newest = (key, tag)
    return newest[1] if newest else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("releases", type=Path)
    parser.add_argument("toolchain", type=Path)
    args = parser.parse_args(argv)
    try:
        releases = json.loads(args.releases.read_text(encoding="utf-8-sig"))
        stable = args.toolchain.read_text(encoding="utf-8")
        tag = newest_rc(releases, stable)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"lean_rc: {exc}", file=sys.stderr)
        return 1
    if tag:
        print(tag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
