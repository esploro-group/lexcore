"""Provision hashing: the one definition every lexcore consumer must share.

``sha256`` of a provision is the hex digest of the UTF-8 encoding of its text after whitespace
normalisation: ``re.sub(r"\\s+", " ", text).strip()`` with Python's Unicode ``\\s`` (so NBSP, tabs
and newlines collapse). The ingest pipeline (``lexcore.ingest.normalize``) uses the same rule.

A *container* (a row marked ``"container": true``: an article, regulation or section with no
text of its own, whose text is in its numbered children) has no text to hash. Its ``sha256`` is
derived from its children instead (SEMANTICS.md, "Container provisions")::

    sha256("lexcore-container/1\\n" + "".join(f"{child_id} {child_sha256}\\n" for each child))

over its direct children in document order. A child is a row of the same document whose nearest
ancestor row (the longest proper prefix of its ``path`` that is a row's path) is the container. A
child that is itself a container contributes its derived hash, so a change to any descendant's
text changes the container's hash. The ``lexcore-container/1`` prefix keeps a derived hash apart
from any text hash.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Mapping, Sequence

__all__ = [
    "CONTAINER_HASH_TAG",
    "EMPTY_SHA256",
    "child_ids",
    "container_sha256",
    "derived_hashes",
    "normalise_text",
    "sha256_hex",
    "text_sha256",
]

_WS = re.compile(r"\s+")

# sha256("") : the hash of no text. No row with redistributed text may carry it (see verify).
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
# Domain tag of a container's derived hash; bump the version if the rule ever changes.
CONTAINER_HASH_TAG = "lexcore-container/1"


def normalise_text(text: str) -> str:
    """Collapse runs of whitespace to one space and strip both ends."""
    return _WS.sub(" ", text).strip()


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def text_sha256(text: str) -> str:
    """sha256 of the UTF-8 encoding of the whitespace-normalised provision text."""
    return sha256_hex(normalise_text(text))


def container_sha256(children: Iterable[tuple[str, str]]) -> str:
    """Derived hash of a container from its direct children's ``(id, sha256)`` in document order."""
    body = "".join(f"{cid} {sha}\n" for cid, sha in children)
    return sha256_hex(f"{CONTAINER_HASH_TAG}\n{body}")


def child_ids(rows: Iterable[tuple[str, Sequence[str]]]) -> dict[str, list[str]]:
    """``{id: [direct child ids in document order]}`` for the ``(id, path)`` rows of one document.

    A row's parent is the row whose path is the longest proper prefix of its own path."""
    rows = [(pid, tuple(path)) for pid, path in rows]
    by_path = {path: pid for pid, path in rows}
    out: dict[str, list[str]] = {pid: [] for pid, _ in rows}
    for pid, path in rows:
        parent = next(
            (by_path[path[:i]] for i in range(len(path) - 1, 0, -1) if path[:i] in by_path), None
        )
        if parent is not None:
            out[parent].append(pid)
    return out


def derived_hashes(rows: Sequence[Mapping]) -> dict[str, str]:
    """``{id: derived sha256}`` for every row of one document marked ``container``.

    ``rows`` are provision mappings (``id``, ``path``, ``sha256``, optional ``container``) in
    document order. Nested containers are resolved bottom-up, from their own children."""
    kids = child_ids((r["id"], r["path"]) for r in rows)
    by_id = {r["id"]: r for r in rows}
    memo: dict[str, str] = {}

    def sha(pid: str) -> str:
        r = by_id[pid]
        if not r.get("container"):
            return r["sha256"]
        if pid not in memo:
            memo[pid] = container_sha256((c, sha(c)) for c in kids[pid])
        return memo[pid]

    return {r["id"]: sha(r["id"]) for r in rows if r.get("container")}
