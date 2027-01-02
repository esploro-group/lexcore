"""Read-only lookups over the corpus, the registry and the jurisdiction register.

This is the query layer shared by ``lexcore show`` and the ``lexcore mcp`` server. Nothing here
writes a file, fetches from the network or runs Lean: every answer comes from the committed
``corpus/``, ``index/registry.json`` and ``register/``.

Text whose licence does not allow redistribution (``store_text: false``) is never returned: such a
provision is answered with its hash and metadata only.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from . import leangen, registry
from .corpus import Corpus, Provision, read_jsonl
from .drift import is_stale, text_diff
from .hashing import normalise_text, text_sha256
from .ingest.manifest import load_manifest

# Corpus source -> register code (ISO 3166-1 alpha-2, ``eu``). Sources not listed here are
# matched by the host of their source URL against the URLs in ``register/<code>.yml``.
SOURCE_JURISDICTION = {
    "legislation-uk": "gb",
    "fca-handbook": "gb",
    "eurlex": "eu",
    "ecfr": "us",
    "uscode": "us",
    "justice-ca": "ca",
}
# Lean module segment (``Lexcore.<X>.…``) -> register code. Others are lower-cased.
MODULE_JURISDICTION = {"UK": "gb", "INTL": "intl"}
# Observation kinds that account for a carve-out marker (FORMALISATION.md, section 7).
MARKER_KINDS = {"carve-out", "cross-reference", "scope"}


class Lookup:
    """One loaded view of a corpus directory and the repository around it."""

    def __init__(self, corpus: Path) -> None:
        self.corpus_dir = Path(corpus)
        self.root = self.corpus_dir.resolve().parent
        self.manifest = load_manifest(self.corpus_dir)
        self.corpus: Corpus = registry.load_corpus(self.corpus_dir)
        self.registry = registry.load(self.root)
        self._citers = registry.citers(self.root)
        self._entries = {e["path"]: e for e in self.manifest["docs"]}
        self._names: dict[str, dict[str, str]] = {}
        self._versions: dict[str, list[Provision]] | None = None

    # -- provisions -------------------------------------------------------------------------

    def _entry(self, p: Provision) -> dict:
        return self._entries[self.corpus.doc_of(p.id)]

    def lean_name(self, p: Provision) -> str:
        entry = self._entry(p)
        path = entry["path"]
        if path not in self._names:
            provs = [q for q in self.corpus.provisions.values() if self.corpus.doc_of(q.id) == path]
            self._names[path] = leangen.names_for(provs)
        mod, _ = leangen.module_path(entry["source"], entry["doc"])
        return f"{mod}.{self._names[path][p.id]}"

    def provision(self, provision_id: str) -> dict | None:
        """The ``lexcore show --json`` record, or None if the id is not in the corpus."""
        p = self.corpus.get(provision_id)
        if p is None:
            return None
        entry = self._entry(p)
        return {
            "id": p.id,
            "source": p.source,
            "doc": p.doc,
            "kind": p.kind,
            "heading": p.heading,
            "as_of": p.as_of,
            "sha256": p.sha256,
            "sha256_verified": self._verified(p),
            # A container has no text of its own: its hash is derived from its children's ids
            # and hashes (SEMANTICS.md, "Container provisions"), and a pin on it moves when any
            # of them changes.
            "container": p.container,
            "children": self.corpus.children(p.id),
            "source_url": p.source_url,
            "licence": p.licence,
            "attribution": entry.get("attribution"),
            "store_text": p.store_text,
            "text": p.text if p.store_text else None,
            "exception_markers": [m.model_dump() for m in p.exception_markers],
            "lean": self.lean_name(p),
            "cited_by": self._citers.get(p.id, []),
            "jurisdiction": self.jurisdiction_of_source(p.source, p.source_url),
        }

    def _verified(self, p: Provision) -> bool | None:
        if p.container:  # derived from the children's hashes, which are kept even when withheld
            return self.corpus.computed_sha256(p.id) == p.sha256
        return None if not p.store_text else text_sha256(p.text) == p.sha256

    def suggest(self, provision_id: str, limit: int = 5) -> list[str]:
        """Ids close to an unknown one (same prefix, longest first), to help a caller recover."""
        stem = provision_id
        while stem:
            hits = sorted(i for i in self.corpus.provisions if i.startswith(stem))
            if hits:
                return hits[:limit]
            stem = stem[:-1]
        return []

    def versions(self, provision_id: str) -> list[Provision]:
        """Every kept version of one provision, oldest ``as_of`` first.

        A version is one corpus row for the id: today each id has exactly one row, but the
        index is built from the manifest files directly (not the id-keyed corpus, which keeps
        only the first row per id), so a corpus that keeps several rows per id -- one per
        ``as_of`` -- is answered in full. Rows with the same ``as_of`` and hash collapse to
        one; the same ``as_of`` with different hashes is kept as two versions and reported
        as ambiguous by :meth:`diff_versions` if selected by date alone."""
        if self._versions is None:
            index: dict[str, list[Provision]] = {}
            for entry in self.manifest["docs"]:
                for p in read_jsonl(self.corpus_dir / entry["path"]):
                    rows = index.setdefault(p.id, [])
                    dup = next(
                        (q for q in rows if q.as_of == p.as_of and q.sha256 == p.sha256), None
                    )
                    if dup is None:
                        rows.append(p)
                    else:
                        # Same version kept twice: fail closed on licence/container flags.
                        dup.store_text = dup.store_text and p.store_text
                        dup.container = dup.container or p.container
            for rows in index.values():
                rows.sort(key=lambda p: (p.as_of or "", p.sha256))
            self._versions = index
        return list(self._versions.get(provision_id, []))

    @staticmethod
    def _version_record(p: Provision) -> dict:
        return {
            "as_of": p.as_of,
            "sha256": p.sha256,
            "store_text": p.store_text,
            "container": p.container,
            "licence": p.licence,
            "source_url": p.source_url,
            "sha256_verified": None
            if not p.store_text or p.container
            else text_sha256(p.text) == p.sha256,
            # Withheld text is never returned, in a diff or otherwise.
            "text": p.text if p.store_text and not p.container else None,
        }

    def diff_versions(
        self,
        provision_id: str,
        from_as_of: str | None = None,
        to_as_of: str | None = None,
    ) -> dict | None:
        """Compare two kept versions of one provision (oldest to newest by default).

        Returns None if the id is not in the corpus. Raises ValueError if a requested
        ``as_of`` is not a kept version, or names two different hashes. With only one kept
        version the result says so explicitly (``single_version``) instead of inventing a
        comparison. The diff reuses :func:`lexcore.drift.text_diff`; it is null when either
        side's text is withheld (``store_text: false``) or is a container, in which case
        ``changed`` still reports whether the hashes differ."""
        if self.corpus.get(provision_id) is None and not (
            self._versions and provision_id in self._versions
        ):
            return None  # unknown id: do not build the version index just to say so
        rows = self.versions(provision_id)
        if not rows:
            return None

        def pick(as_of: str | None, default: Provision) -> Provision:
            if as_of is None:
                return default
            hits = [p for p in rows if p.as_of == as_of]
            if not hits:
                known = ", ".join(p.as_of or "(no as_of)" for p in rows)
                raise ValueError(
                    f"no version of {provision_id!r} as of {as_of!r}; kept versions: {known}"
                )
            if len({p.sha256 for p in hits}) > 1:
                raise ValueError(
                    f"version {as_of!r} of {provision_id!r} is ambiguous: "
                    f"{len(hits)} different hashes are kept for that date"
                )
            return hits[0]

        # A default endpoint on a date kept with two hashes is as ambiguous as naming it.
        if from_as_of is None and len({p.sha256 for p in rows if p.as_of == rows[0].as_of}) > 1:
            raise ValueError(
                f"oldest version of {provision_id!r} is ambiguous: "
                f"{rows[0].as_of!r} is kept with different hashes"
            )
        if to_as_of is None and len({p.sha256 for p in rows if p.as_of == rows[-1].as_of}) > 1:
            raise ValueError(
                f"newest version of {provision_id!r} is ambiguous: "
                f"{rows[-1].as_of!r} is kept with different hashes"
            )
        old = pick(from_as_of, rows[0])
        new = pick(to_as_of, rows[-1])
        single = len(rows) == 1
        withheld = not (old.store_text and new.store_text)
        container = old.container or new.container
        if single:
            diff = None if (withheld or container) else []
            note = (
                "only one version of this provision is kept in the corpus "
                f"(as of {rows[0].as_of or 'unknown'}); there is nothing to diff against yet"
                + ("; its text is withheld (store_text: false)" if withheld else "")
            )
        elif withheld:
            diff = None
            note = (
                "at least one side's text is withheld under its licence "
                "(store_text: false), so no diff is shown"
            )
        elif container:
            diff = None
            note = "a container has no text of its own; compare its children's versions"
        else:
            diff = text_diff(
                old.text,
                new.text,
                old_label=f"from {old.as_of or 'unknown'}",
                new_label=f"to {new.as_of or 'unknown'}",
            )
            note = None
        return {
            "id": provision_id,
            "single_version": single,
            "versions": [
                {
                    "as_of": p.as_of,
                    "sha256": p.sha256,
                    "store_text": p.store_text,
                    "container": p.container,
                }
                for p in rows
            ],
            "from": self._version_record(old),
            "to": self._version_record(new),
            "changed": old.sha256 != new.sha256,
            "diff": diff,
            "note": note,
        }

    def search(
        self,
        query: str,
        source: str | None = None,
        jurisdiction: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        """Provisions whose id, heading or text contain every term of ``query`` (case-folded).

        Withheld text is not searched. Results are ranked by heading hits, then text hits."""
        terms = [t for t in normalise_text(query).casefold().split() if t]
        if not terms:
            return []
        scored = []
        for p in self.corpus.provisions.values():
            if source and p.source != source:
                continue
            if jurisdiction and self.jurisdiction_of_source(p.source, p.source_url) != (
                jurisdiction.lower()
            ):
                continue
            head = f"{p.id} {p.heading or ''}".casefold()
            body = normalise_text(p.text).casefold() if p.store_text else ""
            if not all(t in head or t in body for t in terms):
                continue
            score = sum(3 * head.count(t) + body.count(t) for t in terms)
            scored.append((-score, p.id, p, body))
        scored.sort(key=lambda s: (s[0], s[1]))
        out = []
        for _, _, p, body in scored[: max(1, min(limit, 100))]:
            out.append(
                {
                    "id": p.id,
                    "heading": p.heading,
                    "kind": p.kind,
                    "sha256": p.sha256,
                    "store_text": p.store_text,
                    "snippet": _snippet(normalise_text(p.text), body, terms) if body else None,
                }
            )
        return out

    # -- observations -----------------------------------------------------------------------

    def modules(self) -> list[dict]:
        return self.registry.get("modules", [])

    def observations(
        self, module: str | None = None, provision: str | None = None, obs_id: str | None = None
    ) -> list[dict]:
        """Observations, filtered by module prefix, provision id (and its sub-provisions) or id."""
        out = []
        for m in self.modules():
            if module and not m["module"].startswith(module):
                continue
            for o in m.get("observations", []):
                if obs_id and o["id"] != obs_id:
                    continue
                if provision and not _within(o["provision"], provision):
                    continue
                out.append({**o, "module": m["module"]})
        return out

    def marker_coverage(self, module: str) -> dict | None:
        """For one formalisation: every carve-out marker in every provision it pins, and the
        observations (carve-out, cross-reference or scope) that may account for it: on the same
        provision, an enclosing one, or one within it (a chapeau such as "does not apply if—" is
        usually accounted for limb by limb). ``uncovered`` lists markers with no candidate.

        This is a mechanical first pass for FORMALISATION.md's review checklist; whether a
        candidate observation really accounts for the marker is a reading of its text."""
        m = next((x for x in self.modules() if x["module"] == module), None)
        if m is None:
            return None
        obs = [o for o in m.get("observations", []) if o["kind"] in MARKER_KINDS]
        rows, uncovered = [], []
        for c in m.get("citations", []):
            p = self.corpus.get(c["id"])
            if p is None:
                continue
            for mk in p.exception_markers:
                cands = [
                    {"id": o["id"], "kind": o["kind"], "provision": o["provision"], "relation": rel}
                    for o in obs
                    if (rel := _relation(p.id, o["provision"]))
                ]
                row = {
                    "provision": p.id,
                    "marker_id": mk.marker_id,
                    "marker_kind": mk.kind,
                    "marker_text": mk.text if p.store_text else None,
                    "refs": mk.refs,
                    "candidate_observations": cands,
                }
                rows.append(row)
                if not cands:
                    uncovered.append(f"{p.id}#{mk.marker_id}")
        return {
            "module": module,
            "cited_provisions": len(m.get("citations", [])),
            "markers": len(rows),
            "uncovered": uncovered,
            "rows": rows,
        }

    # -- coverage and drift -----------------------------------------------------------------

    def jurisdiction_of_source(self, source: str, url: str | None = None) -> str | None:
        if source in SOURCE_JURISDICTION:
            return SOURCE_JURISDICTION[source]
        host = _site(url or "")
        if not host:
            return None
        # The law portal first (EU-member files also list EUR-Lex), then any URL in the file;
        # exact host or subdomain first, then the same registered domain (elaws. vs laws.).
        for same in (_same_or_sub, _same_base):
            for field in ("portal", "hosts"):
                for code, info in self.register().items():
                    if any(same(host, h) for h in info[field]):
                        return code
        return None

    def register(self) -> dict[str, dict]:
        """``register/<code>.yml`` summarised without a YAML parser: name, priority tier,
        instrument count and the URL hosts it mentions. Empty outside a source checkout."""
        if not hasattr(self, "_register"):
            out: dict[str, dict] = {}
            for f in sorted((self.root / "register").glob("*.yml")):
                text = f.read_text(encoding="utf-8")
                code = _field(text, "code") or f.stem
                hosts = {_site(u) for u in re.findall(r"https?://[^\s\"'),]+", text)}
                block = re.search(r"^law_portal:\n((?:[ ].*\n?)+)", text, flags=re.M)
                portal = re.findall(r"https?://[^\s\"'),]+", block.group(1)) if block else []
                out[code] = {
                    "name": _field(text, "jurisdiction") or code,
                    "priority": _field(text, "priority"),
                    "instruments": len(re.findall(r"^  - id:", text, flags=re.M)),
                    "hosts": sorted(h for h in hosts if h),
                    "portal": sorted({h for h in map(_site, portal) if h}),
                }
            self._register = out
        return self._register

    def coverage(self) -> dict:
        """Per jurisdiction: corpus documents and provisions, formalised modules, observations,
        and the register's planned instruments and priority tier."""
        rows: dict[str, dict] = {}

        def row(code: str) -> dict:
            reg = self.register().get(code, {})
            return rows.setdefault(
                code,
                {
                    "code": code,
                    "name": reg.get("name", code),
                    "priority": reg.get("priority"),
                    "register_instruments": reg.get("instruments", 0),
                    "documents": [],
                    "provisions": 0,
                    "modules": [],
                    "observations": 0,
                },
            )

        for code in self.register():
            row(code)
        for e in self.manifest["docs"]:
            first = next(
                (p for p in self.corpus.provisions.values() if p.source == e["source"]), None
            )
            code = self.jurisdiction_of_source(e["source"], first.source_url if first else None)
            r = row(code or "unknown")
            r["documents"].append(e["doc"])
            r["provisions"] += e.get("provisions", 0)
        for m in self.modules():
            seg = m["module"].split(".")[1] if m["module"].count(".") >= 1 else "unknown"
            r = row(MODULE_JURISDICTION.get(seg, seg.lower()))
            r["modules"].append(m["module"])
            r["observations"] += len(m.get("observations", []))
        out = sorted(
            rows.values(),
            key=lambda r: (-len(r["modules"]), -r["provisions"], str(r["priority"]), r["code"]),
        )
        return {
            "jurisdictions": out,
            "totals": {
                "documents": len(self.manifest["docs"]),
                "provisions": len(self.corpus.provisions),
                "modules": len(self.modules()),
                "observations": sum(len(m.get("observations", [])) for m in self.modules()),
                "with_corpus": sum(1 for r in out if r["documents"]),
                "with_formalisations": sum(1 for r in out if r["modules"]),
            },
        }

    def drift_status(self, days: int = 30, today: date | None = None) -> dict:
        """When each document was last confirmed identical to its source (``checked_at``), and
        which are stale. Read from the manifest only: the weekly drift job does the fetching."""
        t = today or date.today()
        docs = []
        for e in self.manifest["docs"]:
            c = e.get("checked_at")
            age = (t - date.fromisoformat(c[:10])).days if c else None
            docs.append(
                {
                    "path": e["path"],
                    "source": e["source"],
                    "doc": e["doc"],
                    "as_of": e.get("as_of"),
                    "checked_at": c,
                    "days_since_check": age,
                    "stale": is_stale(age, days),
                    "content_digest": e.get("content_digest"),
                }
            )
        return {
            "threshold_days": days,
            "today": t.isoformat(),
            "stale": [d["path"] for d in docs if d["stale"]],
            "documents": docs,
            "how_checked": (
                "A weekly workflow (.github/workflows/drift.yml) re-fetches every document from "
                "its primary source and opens a 'source-drift' issue per changed document. "
                "Nothing is re-pinned automatically."
            ),
        }


def _within(pid: str, ancestor: str) -> bool:
    """``pid`` is ``ancestor`` or one of its sub-provisions (``21(2)(a)`` within ``21(2)``)."""
    return pid == ancestor or (pid.startswith(ancestor) and pid[len(ancestor)] in "(/.-#")


def _site(url: str) -> str:
    """The part of a URL that identifies a publisher: its host without ``www.``, or
    ``github.com/<org>/<repo>`` for files served from GitHub (raw or not)."""
    u = urlparse(url)
    host = (u.hostname or "").removeprefix("www.")
    if host in ("github.com", "raw.githubusercontent.com"):
        parts = [x for x in u.path.split("/") if x][:2]
        return "github.com/" + "/".join(parts) if len(parts) == 2 else ""
    return host


def _same_or_sub(host: str, h: str) -> bool:
    return host == h or host.endswith("." + h)


def _same_base(host: str, h: str) -> bool:
    """Same last three labels (``e-gov.go.jp``), or last two for short hosts (``sec.gov``)."""

    def base(x: str) -> str:
        labels = x.split("/")[0].split(".")
        return ".".join(labels[-3:] if len(labels) > 2 and len(labels[-1]) == 2 else labels[-2:])

    return "/" not in host and "/" not in h and base(host) == base(h)


def _relation(pid: str, obs_provision: str) -> str | None:
    if pid == obs_provision:
        return "same"
    if _within(pid, obs_provision):
        return "enclosing"
    if _within(obs_provision, pid):
        return "within"
    return None


def _field(text: str, key: str) -> str | None:
    m = re.search(rf"^{key}:\s*\"?([^\"\n]+?)\"?\s*$", text, flags=re.M)
    return m.group(1) if m else None


def _snippet(text: str, folded: str, terms: list[str], width: int = 160) -> str:
    i = min((folded.find(t) for t in terms if folded.find(t) >= 0), default=0)
    start = max(0, i - width // 3)
    s = text[start : start + width]
    return ("…" if start else "") + s + ("…" if start + width < len(text) else "")
