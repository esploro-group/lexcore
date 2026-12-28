"""Check stored ``lexcore-ref/1`` references against the pinned corpus."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .registry import load_corpus


@dataclass(frozen=True)
class RefResult:
    line: int
    status: str
    id: str
    error: str | None = None


def verify_refs(corpus_dir: Path | str, text: str) -> list[RefResult]:
    """Check each non-blank JSON Lines reference against the corpus."""
    corpus = load_corpus(Path(corpus_dir))
    results: list[RefResult] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            ref = json.loads(line)
        except json.JSONDecodeError:
            results.append(RefResult(lineno, "malformed", "", "invalid JSON"))
            continue
        if not isinstance(ref, dict):
            results.append(RefResult(lineno, "malformed", "", "not a JSON object"))
            continue
        if "id" not in ref:
            results.append(RefResult(lineno, "malformed", "", "missing id"))
            continue
        if "sha256" not in ref:
            results.append(RefResult(lineno, "malformed", "", "missing sha256"))
            continue
        if not isinstance(ref["id"], str):
            results.append(RefResult(lineno, "malformed", "", "id must be a string"))
            continue
        if not isinstance(ref["sha256"], str):
            results.append(RefResult(lineno, "malformed", "", "sha256 must be a string"))
            continue
        pid = ref["id"]
        provision = corpus.get(pid)
        if provision is None:
            status = "unknown"
        elif provision.sha256 == ref["sha256"]:
            status = "ok"
        else:
            status = "changed"
        results.append(RefResult(lineno, status, pid))
    return results
