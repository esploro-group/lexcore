"""Check stored ``lexcore-ref/1`` references against the pinned corpus."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .ingest.manifest import load_manifest
from .registry import load_corpus

SCHEMA = "lexcore-ref/1"
SHA256_PATTERN = "^[0-9a-f]{64}$"
OPTIONAL_FIELDS = ("doc", "as_of", "content_digest", "source_url", "licence")


@dataclass(frozen=True)
class RefResult:
    line: int
    status: str
    id: str
    error: str | None = None
    notes: tuple[str, ...] = ()
    sha256: str = ""

    def as_dict(self) -> dict[str, object]:
        if self.status == "malformed":
            return {"line": self.line, "status": self.status, "error": self.error}
        return {
            "line": self.line,
            "status": self.status,
            "id": self.id,
            "sha256": self.sha256,
            "notes": list(self.notes),
        }


def _problem(ref: object) -> str | None:
    if not isinstance(ref, dict):
        return "not a JSON object"
    if "id" not in ref:
        return "missing id"
    if "sha256" not in ref:
        return "missing sha256"
    if not isinstance(ref["id"], str):
        return "id must be a string"
    if not ref["id"]:
        return "id must not be empty"
    if not isinstance(ref["sha256"], str) or not re.fullmatch(SHA256_PATTERN, ref["sha256"]):
        return "sha256 must be 64 lowercase hex characters"
    if "schema" in ref and ref["schema"] != SCHEMA:
        return f"schema must be {SCHEMA}"
    for field in OPTIONAL_FIELDS:
        if field in ref and not isinstance(ref[field], str):
            return f"{field} must be a string"
    return None


def verify_refs(corpus_dir: Path | str, text: str) -> list[RefResult]:
    """Check each non-blank JSON Lines reference against the corpus."""
    corpus = load_corpus(Path(corpus_dir))
    entries = {e["path"]: e for e in load_manifest(corpus_dir)["docs"]}
    results: list[RefResult] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            ref = json.loads(line)
        except json.JSONDecodeError:
            results.append(RefResult(lineno, "malformed", "", "invalid JSON"))
            continue
        if (reason := _problem(ref)) is not None:
            results.append(RefResult(lineno, "malformed", "", reason))
            continue
        assert isinstance(ref, dict)
        pid = ref["id"]
        provision = corpus.get(pid)
        notes: tuple[str, ...] = ()
        if provision is None:
            status = "unknown"
        elif provision.sha256 == ref["sha256"]:
            status = "ok"
            values = {
                "doc": provision.doc,
                "as_of": provision.as_of,
                "content_digest": entries[corpus.doc_of(pid)]["content_digest"],
                "source_url": provision.source_url,
                "licence": provision.licence,
            }
            notes = tuple(
                f"{field} differs"
                for field in OPTIONAL_FIELDS
                if field in ref and ref[field] != values[field]
            )
        else:
            status = "changed"
        results.append(RefResult(lineno, status, pid, notes=notes, sha256=ref["sha256"]))
    return results
