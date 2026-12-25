"""Stored references to provisions (schema ``lexcore-ref/1``) and the check behind
``lexcore verify-ref``: does each one still match the corpus?

The schema is ``schemas/lexcore-ref-1.json``; SEMANTICS.md, "References", describes it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

from .corpus import Corpus

SCHEMA = "lexcore-ref/1"
_SHA256 = re.compile(r"[0-9a-f]{64}")


class RefError(ValueError):
    """The input is not a ``lexcore-ref/1`` reference or a JSON Lines file of them."""


def parse_refs(text: str, name: str = "input") -> list[dict[str, Any]]:
    """One JSON reference, or one per line. An empty input is an error, so that a check of a
    file that lost its references does not pass."""
    try:
        rows = [(name, json.loads(text))]
    except json.JSONDecodeError:
        rows = []
        for n, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append((f"{name}:{n}", json.loads(line)))
            except json.JSONDecodeError as e:
                raise RefError(f"{name}:{n}: invalid JSON: {e.msg}") from None
    if not rows:
        raise RefError(f"{name}: no references")
    for where, ref in rows:
        validate_ref(ref, where)
    return [ref for _, ref in rows]


def validate_ref(ref: Any, where: str) -> None:
    if not isinstance(ref, dict):
        raise RefError(f"{where}: a reference must be a JSON object")
    if ref.get("schema", SCHEMA) != SCHEMA:
        raise RefError(f"{where}: schema is {ref['schema']!r}, expected {SCHEMA!r}")
    if not isinstance(ref.get("id"), str) or not ref["id"]:
        raise RefError(f"{where}: id must be a non-empty string")
    if not isinstance(ref.get("sha256"), str) or not _SHA256.fullmatch(ref["sha256"]):
        raise RefError(f"{where}: sha256 must be 64 lowercase hex digits")


def check_ref(corpus: Corpus, ref: Mapping[str, Any]) -> dict[str, Any]:
    """``ok``, ``changed`` (the corpus has another hash) or ``unknown`` (no such id).

    Only ``id`` and ``sha256`` decide. ``corpus_sha256`` and ``corpus_as_of`` are null for an
    unknown id."""
    p = corpus.get(ref["id"])
    matches = p is not None and p.sha256 == ref["sha256"]
    return {
        "id": ref["id"],
        "status": "unknown" if p is None else "ok" if matches else "changed",
        "sha256": ref["sha256"],
        "corpus_sha256": p.sha256 if p else None,
        "corpus_as_of": p.as_of if p else None,
    }
