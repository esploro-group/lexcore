"""Corpus of verbatim provisions: JSONL read/write and provision lookup.

Layout: ``<root>/<source>/<doc>.jsonl``, one provision per line (see SEMANTICS.md, "Corpus
provision"). A consumer names the docs it may cite (``fca-handbook/COBS-4``, ...); each doc is
looked up in the corpus roots in order and the first file found is used.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .hashing import child_ids, container_sha256, text_sha256

MarkerKind = Literal[
    "unless",
    "except",
    "does_not_apply",
    "other_than",
    "subject_to",
    "notwithstanding",
    "provided_that",
    "save_where",
    "exemption",
    "cross_ref_exception",
    "derogation",
    "without_prejudice",
    "transitional",
    "reasonable_belief",
    "member_state_option",
]

ProvisionKind = Literal["rule", "guidance", "evidential", "definition", "recital", "other"]


class CorpusError(ValueError):
    pass


class ExceptionMarker(BaseModel):
    model_config = ConfigDict(extra="allow")

    marker_id: str
    kind: MarkerKind
    # None on a container's marker: it covers the whole container (SEMANTICS.md).
    span: tuple[int, int] | None = None
    text: str = ""
    refs: list[str] = Field(default_factory=list)


class Provision(BaseModel):
    # extra="allow": ingestion may add fields; we never drop them when re-writing.
    model_config = ConfigDict(extra="allow")

    id: str
    source: str
    doc: str
    path: list[str] = Field(default_factory=list)
    kind: ProvisionKind
    heading: str | None = None
    text: str = ""
    sha256: str
    source_url: str | None = None
    as_of: str | None = None
    retrieved_at: str | None = None
    licence: str | None = None
    store_text: bool = True
    exception_markers: list[ExceptionMarker] = Field(default_factory=list)
    refs: list[str] = Field(default_factory=list)
    # True for a row with no text of its own whose text is in its children; its sha256 is then
    # derived from its children's ids and hashes (SEMANTICS.md, "Container provisions").
    container: bool = False

    def computed_sha256(self) -> str | None:
        """Hash recomputed from the stored text, or None when the text is not redistributed or
        the row is a container (its hash comes from its children: ``Corpus.computed_sha256``)."""
        if not self.store_text or self.container:
            return None
        return text_sha256(self.text)

    def marker(self, marker_id: str) -> ExceptionMarker | None:
        for m in self.exception_markers:
            if m.marker_id == marker_id:
                return m
        return None

    def marker_refs(self) -> list[str]:
        return [f"{self.id}#{m.marker_id}" for m in self.exception_markers]


def default_corpus_dir(*, local_dir: Path | None = None) -> Path:
    """Resolve the environment override, an optional local corpus, or the package corpus.

    The local directory is used only if it contains a manifest. With no local directory,
    the fallback is the installed wheel's bundled corpus or the source checkout's corpus.
    """
    import os

    env = os.environ.get("LEXCORE_CORPUS")
    if env:
        return Path(env)
    if local_dir is not None and (local_dir / "MANIFEST.json").is_file():
        return local_dir
    bundled = Path(__file__).resolve().parent / "_corpus"  # installed wheel
    if bundled.is_dir():
        return bundled
    return Path(__file__).resolve().parents[2] / "corpus"


def split_marker_ref(ref: str) -> tuple[str, str]:
    """``"fca:COBS 4.12A.13R#m1"`` -> ``("fca:COBS 4.12A.13R", "m1")``."""
    pid, sep, mid = ref.rpartition("#")
    if not sep or not pid or not mid:
        raise ValueError(
            f"marker reference {ref!r} is not of the form '<provision-id>#<marker-id>'"
        )
    return pid, mid


def parse_line(line: bytes, path: str | Path, lineno: int) -> dict:
    """One corpus line as a JSON object, or a ``CorpusError`` naming the file and the line."""
    try:
        row = json.loads(line.decode("utf-8"))
    except ValueError as e:  # JSONDecodeError or UnicodeDecodeError (a truncated character)
        raise CorpusError(f"{path}:{lineno}: invalid JSON ({e})") from e
    if not isinstance(row, dict):
        raise CorpusError(f"{path}:{lineno}: invalid JSON (not an object)")
    return row


def read_jsonl(path: str | Path) -> list[Provision]:
    out: list[Provision] = []
    p = Path(path)
    with p.open(encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                out.append(Provision.model_validate(json.loads(line)))
            except (json.JSONDecodeError, ValidationError) as e:
                raise CorpusError(f"{p}:{lineno}: invalid provision: {e}") from e
    return out


def write_jsonl(path: str | Path, provisions: Iterable[Provision]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        for prov in provisions:
            row = prov.model_dump(mode="json")
            if not row.get("container"):
                row.pop("container", None)  # written only on container rows
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


class Corpus:
    """An in-memory index of provisions, keyed by provision id."""

    def __init__(self) -> None:
        self.provisions: dict[str, Provision] = {}
        self.files: dict[str, Path] = {}  # doc key -> file loaded
        self.missing_docs: list[str] = []
        self.errors: list[str] = []
        self.duplicates: list[str] = []
        self._origin: dict[str, str] = {}  # provision id -> doc key
        self._children: dict[str, dict[str, list[str]]] = {}  # doc key -> child index

    @classmethod
    def from_provisions(cls, provisions: Iterable[Provision], doc: str = "<memory>") -> Corpus:
        c = cls()
        c._add(doc, provisions)
        return c

    @classmethod
    def load(cls, docs: Sequence[str], roots: Sequence[str | Path]) -> Corpus:
        c = cls()
        for doc in docs:
            found = None
            for root in roots:
                candidate = Path(root) / f"{doc}.jsonl"
                if candidate.is_file():
                    found = candidate
                    break
            if found is None:
                c.missing_docs.append(doc)
                continue
            c.files[doc] = found
            try:
                c._add(doc, read_jsonl(found))
            except CorpusError as e:
                c.errors.append(str(e))
        return c

    def _add(self, doc: str, provisions: Iterable[Provision]) -> None:
        self._children.pop(doc, None)
        for p in provisions:
            if p.id in self.provisions:
                self.duplicates.append(p.id)
                continue
            self.provisions[p.id] = p
            self._origin[p.id] = doc

    def get(self, provision_id: str) -> Provision | None:
        return self.provisions.get(provision_id)

    def __contains__(self, provision_id: object) -> bool:
        return provision_id in self.provisions

    def sha256_of(self, provision_id: str) -> str | None:
        p = self.provisions.get(provision_id)
        return p.sha256 if p else None

    def doc_of(self, provision_id: str) -> str | None:
        return self._origin.get(provision_id)

    def children(self, provision_id: str) -> list[str]:
        """Ids of a provision's direct children (same document), in document order."""
        doc = self._origin.get(provision_id)
        if doc is None:
            return []
        if doc not in self._children:
            rows = [
                (p.id, p.path) for pid, p in self.provisions.items() if self._origin[pid] == doc
            ]
            self._children[doc] = child_ids(rows)
        return self._children[doc].get(provision_id, [])

    def computed_sha256(self, provision_id: str) -> str | None:
        """The hash a provision should carry, recomputed: from its text, or for a container from
        its children (nested containers resolved bottom-up). None if unknown or text withheld."""
        p = self.provisions.get(provision_id)
        if p is None:
            return None
        if not p.container:
            return p.computed_sha256()
        return container_sha256(
            (c, self.computed_sha256(c) or self.provisions[c].sha256)
            for c in self.children(provision_id)
        )


def export_lines(root: Path, filters: list[tuple[str, str]]) -> list[bytes]:
    """Keep the original JSON, including any omitted fields."""
    from fnmatch import fnmatchcase

    rows = []
    for file in root.rglob("*.jsonl"):
        with file.open("rb") as stream:
            for lineno, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                record = parse_line(line, file, lineno)
                if all(
                    fnmatchcase("/".join(record["path"]) if key == "path" else record[key], pattern)
                    for key, pattern in filters
                ):
                    rows.append((record["id"], line.rstrip(b"\r\n") + b"\n"))
    return [line for _, line in sorted(rows)]
