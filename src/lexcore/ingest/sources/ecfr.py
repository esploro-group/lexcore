"""eCFR connector (US Code of Federal Regulations; public domain).

Content: eCFR XML (GPO DIV8 sections and DIV9 part appendices). The versioner API's
``/full/`` endpoint is the natural source, but
``www.ecfr.gov/robots.txt`` disallows ``/api/versioner/v1/full/`` for all user
agents, so by default we read the same daily eCFR XML from the GovInfo bulk-data repository
(``govinfo.gov/bulkdata/ECFR/title-N/ECFR-titleN.xml``, robots-permitted) and use the versioner
``/versions/`` endpoint (permitted) only for version dates. If robots ever permits ``/full/``,
sections can also use historical ``as_of`` dates. Appendices use current bulk XML only.

Segmentation goes to paragraph level. CFR paragraphs are a flat list of ``<P>`` elements whose
hierarchy is implied by their labels: (a) > (1) > (i) > (A) > (<I>1</I>) > (<I>i</I>). Ambiguous
labels ((i), (v), (x) as letters or roman numerals) are resolved with one label of lookahead.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from urllib.parse import quote

from lxml import etree

from ..core import DocMeta, Draft, Resolver, finalize
from ..markers import RefHit
from ..normalize import slugify

LICENCE = "public-domain"
VERSIONS_URL = "https://www.ecfr.gov/api/versioner/v1/versions/title-{title}.json"
FULL_URL = "https://www.ecfr.gov/api/versioner/v1/full/{date}/title-{title}.xml?section={section}"
BULK_URL = "https://www.govinfo.gov/bulkdata/ECFR/title-{title}/ECFR-title{title}.xml"
SECTION_URL = "https://www.ecfr.gov/current/title-{title}/section-{section}"

ITALIC_TAGS = {"I", "E"}  # <E T="03"> is italic in GPO markup; <E T="01"> etc. treated alike
SKIP_TAGS = {"HEAD", "CITA", "EDNOTE", "SECAUTH", "AUTH", "SOURCE", "APPRO", "EFFDNOT", "FTNT"}
_O, _C = "\x01", "\x02"  # italic open/close sentinels inside flattened paragraph text

_APPENDIX_DOC = re.compile(r"\s*(\d+)\s*CFR\s+Part\s+(\d+)\s+Appendix\s+([A-Z0-9]+)\s*", re.I)


def parse_doc(doc: str) -> tuple[str, str]:
    m = re.fullmatch(r"\s*(\d+)\s*CFR\s*(?:§\s*)?([\w.\-()]+)\s*", doc, re.I)
    if not m:
        raise ValueError(
            f"expected a section like '17 CFR 240.15l-1' or a part-qualified appendix "
            f"like '17 CFR Part 38 Appendix C', got {doc!r}"
        )
    return m.group(1), m.group(2)


def id_prefix(title: str, section: str) -> str:
    return f"ecfr:{title}-CFR-{section}"


# -- labels --------------------------------------------------------------------------------

_ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}


def roman_value(s: str) -> int | None:
    s = s.lower()
    if not s or any(c not in _ROMAN for c in s) or not re.fullmatch(r"x{0,3}(ix|iv|v?i{0,3})", s):
        return None
    total = 0
    for i, c in enumerate(s):
        v = _ROMAN[c]
        total += -v if i + 1 < len(s) and _ROMAN[s[i + 1]] > v else v
    return total or None


def alpha_value(s: str) -> int | None:
    s = s.lower()
    if re.fullmatch(r"[a-z]", s):
        return ord(s) - 96
    if re.fullmatch(r"([a-z])\1", s):  # (aa), (bb) ...
        return 26 + ord(s[0]) - 96
    return None


RANK = {"alpha": 0, "num": 1, "roman": 2, "ALPHA": 3, "inum": 4, "iroman": 5, "ialpha": 5}


def label_candidates(label: str, italic: bool) -> list[tuple[str, int]]:
    """Possible (type, ordinal) readings of a paragraph label."""
    out: list[tuple[str, int]] = []
    if label.isdigit():
        out.append(("inum" if italic else "num", int(label)))
    elif label.isupper():
        v = alpha_value(label)
        if v:
            out.append(("ALPHA", v))
    else:
        rv = roman_value(label)
        if rv:
            out.append(("iroman" if italic else "roman", rv))
        av = alpha_value(label)
        if av:
            out.append(("ialpha" if italic else "alpha", av))
    return out


@dataclass
class Level:
    type: str
    label: str
    ord: int


def _options(
    stack: list[Level], cands: list[tuple[str, int]], rank: dict[str, int] = RANK
) -> list[tuple[float, int, str, int]]:
    """Score each placement: (score, depth, type, ordinal)."""
    opts = []
    for t, ordv in cands:
        placed = False
        for k in range(len(stack) - 1, -1, -1):
            if stack[k].type == t:
                opts.append((3.0 if ordv == stack[k].ord + 1 else 1.0, k, t, ordv))
                placed = True
                break
        if not placed:
            top_rank = rank.get(stack[-1].type, -1) if stack else -1
            deeper = rank.get(t, 9) > top_rank
            opts.append(
                ((2.0 if ordv == 1 else 0.2) * (1.0 if deeper else 0.25), len(stack), t, ordv)
            )
    return opts


def place_label(
    stack: list[Level],
    label: str,
    italic: bool,
    nxt: tuple[str, bool] | None,
    rank: dict[str, int] = RANK,
) -> list[Level]:
    """Return the new stack after placing ``label`` (with one label of lookahead)."""
    cands = label_candidates(label, italic)
    if not cands:
        cands = [("alpha", 1)]
    best = None
    for score, depth, t, ordv in _options(stack, cands, rank):
        new = [*stack[:depth], Level(t, label, ordv)]
        total = score
        if nxt is not None:
            ncands = label_candidates(*nxt)
            nopts = _options(new, ncands, rank)
            total += max((o[0] for o in nopts), default=0) * 0.9
        if best is None or total > best[0]:
            best = (total, new)
    return best[1]


def fmt_label(label: str) -> str:
    return f"({label})"


# -- flattening ----------------------------------------------------------------------------


def flatten(el) -> str:
    """Element text with italic runs wrapped in sentinels; other tags dropped."""
    parts: list[str] = []

    def walk(e, top=False):
        if not top and e.tag in ITALIC_TAGS:
            parts.append(_O)
        if e.text:
            parts.append(e.text)
        for ch in e:
            if ch.tag in ("FTREF",):
                pass
            else:
                walk(ch)
            if ch.tail:
                parts.append(ch.tail)
        if not top and e.tag in ITALIC_TAGS:
            parts.append(_C)

    walk(el, top=True)
    s = "".join(parts)
    s = s.replace(_O + _C, "")
    return " ".join(s.split())


def plain(s: str) -> str:
    return " ".join(s.replace(_O, "").replace(_C, "").split())


_LABEL_RE = re.compile(r"^\s*\(\s*(" + _O + r")?\s*([A-Za-z]{1,4}|\d{1,3})\s*(" + _C + r")?\s*\)")
_LABEL_RE_ITALIC_OUTSIDE = re.compile(r"^\s*" + _O + r"\(([A-Za-z]{1,4}|\d{1,3})\)" + _C)


def split_labels(s: str) -> tuple[list[tuple[str, bool]], str, str]:
    """Split a flattened paragraph into (labels, heading, body)."""
    labels: list[tuple[str, bool]] = []
    heading = ""
    rest = s

    def take_label(r: str):
        m = _LABEL_RE.match(r)
        if m:
            return (m.group(2), bool(m.group(1))), r[m.end() :]
        m = _LABEL_RE_ITALIC_OUTSIDE.match(r)
        if m:
            return (m.group(1), True), r[m.end() :]
        return None, r

    lab, rest = take_label(rest)
    if lab is None:
        return [], "", plain(s)
    labels.append(lab)
    while True:
        lab, rest2 = take_label(rest)
        if lab is None:
            break
        labels.append(lab)
        rest = rest2
    # optional italic heading: "<I>Definitions.</I>", "“<I>Bad Actor” disqualification.</I>",
    # "<I>Specific conditions</I>—", "<I>Executive officer. Executive officer</I> shall mean"
    m = re.match(r"^\s*([“\"]?)" + _O + r"([^" + _C + r"]*)" + _C + r"\s*(—|-{1,2})?\s*", rest)
    if m:
        inner = m.group(1) + m.group(2)
        after = rest[m.end() :]
        if inner.rstrip().endswith(".") or m.group(3) or _LABEL_RE.match(after):
            heading = inner.rstrip().rstrip(".").strip()
            rest = after
        elif ". " in inner:
            head, tail = inner.split(". ", 1)
            heading = head.strip()
            rest = tail + " " + after
    # further labels after the heading: "(b) Conditions—(1) General conditions. ..."
    while True:
        lab, rest2 = take_label(rest)
        if lab is None:
            break
        labels.append(lab)
        rest = rest2
        m = re.match(r"^\s*" + _O + r"([^" + _C + r"]*)" + _C + r"\s*(—)?\s*", rest)
        if m and (m.group(1).rstrip().endswith(".") or m.group(2)):
            # heading of the deeper paragraph; keep the outer heading for the outer paragraph
            heading = heading + "\x00" + m.group(1).rstrip().rstrip(".").strip()
            rest = rest[m.end() :]
    return labels, heading, plain(rest)


# -- section segmentation ------------------------------------------------------------------

_NOTE_TARGET = re.compile(
    r"\bto\s+(?:paragraphs?|§+\s*\d+\.[\w\-]+?(?:\(\d+\)-\d+)?(?=\(|\s|:|$))\s*((?:\([A-Za-z0-9]+\)\s*)*)",
    re.I,
)
_INSTR_RE = re.compile(
    r"^(?P<what>Instructions?|Notes?)(?:\s+(?P<num>\d+))?\s+to\s+(?P<target>(?:paragraphs?|§+)[^:.]*?)\s*[:.]\s*",
    re.I,
)

_DEF_HEAD = re.compile(r"\bdefinitions?\b|\bterms used\b|\bmeaning of\b", re.I)
# An unnumbered definition starts with an italic term, not just any italic emphasis.
_DEF_TERM = re.compile(rf"^{_O}([^{_C}]+){_C}\s+(?:shall\s+)?(?:means?|includes?)\b", re.I)
_DEF_TEXT = re.compile(
    r"^(?:An?\s+|The\s+terms?\s+)?[“\"]?[A-Z][^.;:]{0,150}?[”\"]?\s+(?:means|shall\s+mean|has\s+the\s+meaning|"
    r"includes|shall\s+include)\b"
)


def _target_path(target: str, known_paths: set[tuple[str, ...]]) -> tuple[str, ...] | None:
    labels = re.findall(r"\(\s*([A-Za-z0-9]+)\s*\)", target)
    path = tuple(f"({x})" for x in labels)
    while path and path not in known_paths:
        path = path[:-1]
    return path if path else (() if not labels else None)


def segment_section(
    div, title: str, as_of: str, source_url: str, *, root_key: str | None = None
) -> list[Draft]:
    section = root_key or re.sub(r"^§+\s*", "", div.get("N", "")).strip()
    head_el = div.find("HEAD")
    sec_heading = ""
    if head_el is not None:
        sec_heading = plain(flatten(head_el))
        sec_heading = re.sub(r"^§+\s*[\w.\-()]+\s*", "", sec_heading).rstrip(".").strip()
    prefix = id_prefix(title, section)
    is_def_section = bool(_DEF_HEAD.search(sec_heading))

    root = Draft(
        id=prefix,
        path=[section],
        kind="definition" if is_def_section else "rule",
        heading=sec_heading,
        text="",
        source_url=source_url,
        headings=[sec_heading],
    )
    drafts: list[Draft] = [root]
    scope = root  # The section or unnumbered definition that owns the current list.
    by_path: dict[tuple[str, ...], Draft] = {(): scope}
    para_heading: dict[tuple[str, ...], str] = {}
    stack: list[Level] = []
    current: Draft = root
    current_path: tuple[str, ...] = ()
    attach_to: Draft = root  # where unlabelled paragraphs go

    # Pre-flatten paragraphs so label lookahead is possible.
    items: list[tuple[str, object]] = []
    for el in div:
        if not isinstance(el.tag, str) or el.tag in SKIP_TAGS:
            continue
        if el.tag in ("P", "FP"):
            items.append(("P", flatten(el)))
        elif el.tag == "NOTE":
            items.append(("NOTE", el))
        elif el.tag == "EXTRACT":
            for p in el.iter("P", "FP"):
                items.append(("P", flatten(p)))
        else:
            txt = flatten(el)
            if txt:
                items.append(("P", txt))

    def first_label(i: int) -> tuple[str, bool] | None:
        for kind, val in items[i + 1 :]:
            if kind == "P" and isinstance(val, str):
                labs, _, _ = split_labels(val)
                if labs:
                    return labs[0]
                if _INSTR_RE.match(plain(val)) or (is_def_section and _DEF_TERM.match(val)):
                    return None
        return None

    occurrences: Counter[str] = Counter()

    def duplicate_suffix(base: str) -> str:
        occurrences[base] += 1
        n = occurrences[base]
        return f"[dup-{n}]" if n > 1 else ""

    def new_child(parent: Draft, tag: str, text: str, heading: str, kind: str) -> Draft:
        base = f"{parent.id}[{tag}]"
        if kind == "definition":
            # Keep the suffix outside the slug so "Swap 2" can still use [def:swap-2].
            suffix = duplicate_suffix(base)
            nid = base + suffix
            part = tag + suffix
        else:
            # Notes and instructions retain their existing [note-2] form.
            nid, part, n = base, tag, 1
            while nid in {d.id for d in drafts}:
                n += 1
                part = f"{tag}-{n}"
                nid = f"{parent.id}[{part}]"
        d = Draft(
            id=nid,
            path=[*parent.path, part],
            kind=kind,
            heading=heading,
            text=text,
            source_url=source_url,
            headings=[heading, *parent.headings],
        )
        drafts.append(d)
        return d

    def new_child_note(target: tuple[str, ...] | None, tag: str, text: str, heading: str) -> Draft:
        tgt_path = target if target is not None else current_path
        return new_child(by_path.get(tgt_path, current), tag, text, heading, "guidance")

    for i, (kind, val) in enumerate(items):
        if kind == "NOTE":
            note = val
            hed = note.find("HED")
            hed_txt = plain(flatten(hed)) if hed is not None else "Note"
            body = " ".join(
                plain(flatten(p)) for p in note if p.tag != "HED" and isinstance(p.tag, str)
            )
            num = re.search(r"\bNote\s+(\d+)", hed_txt, re.I)
            if re.match(r"\s*Preliminary", hed_txt, re.I):
                tgt: tuple[str, ...] | None = ()
                tag = "preliminary-note"
            else:
                m = _NOTE_TARGET.search(hed_txt)
                tgt = _target_path(m.group(1), set(by_path)) if m else None
                if m and not m.group(1).strip() and "§" in hed_txt:
                    tgt = ()  # "Note 1 to § 230.501" -> section level
                tag = f"note-{num.group(1)}" if num else "note"
            new_child_note(tgt, tag, body, hed_txt.rstrip(":").strip())
            continue

        s: str = val  # type: ignore[assignment]
        labels, heading, body = split_labels(s)
        if not labels:
            p = plain(s)
            if is_def_section and (match := _DEF_TERM.match(s)):
                # Each term owns a fresh list, even when the preceding list ended at (1).
                term = match.group(1).strip()
                tag = "def:" + slugify(term.lower())
                scope = new_child(root, tag, p, term, "definition")
                current = attach_to = scope
                current_path = ()
                by_path = {(): scope}
                stack.clear()
                continue
            mi = _INSTR_RE.match(p)
            if mi:
                tgt = _target_path(mi.group("target"), set(by_path))
                tag = "instruction" if mi.group("what").lower().startswith("instr") else "note"
                if mi.group("num"):
                    tag += f"-{mi.group('num')}"
                attach_to = new_child_note(
                    tgt, tag, p[mi.end() :], p[: mi.end()].strip().rstrip(":.")
                )
                continue
            attach_to.text = (attach_to.text + " " + p).strip()
            continue

        headings = heading.split("\x00") if heading else []
        for j, lab in enumerate(labels):
            nxt = labels[j + 1] if j + 1 < len(labels) else first_label(i)
            stack = place_label(stack, lab[0], lab[1], nxt)
            path = tuple(fmt_label(lv.label) for lv in stack)
            parent = by_path.get(path[:-1], scope)
            h = headings[j] if j < len(headings) else ""
            # a second heading belongs to the innermost label when two labels share one <P>
            if len(headings) == 2 and len(labels) == 2:
                h = headings[j]
            elif len(headings) == 1 and j > 0:
                h = ""
            own_head = h
            pid = scope.id + "".join(path)
            pid += duplicate_suffix(pid)
            inherited = [x for x in parent.headings if x]
            nearest = own_head or next(iter(inherited), sec_heading)
            kindp = "rule"
            if is_def_section or parent.kind == "definition" or _DEF_HEAD.search(own_head or ""):
                kindp = "definition"
            d = Draft(
                id=pid,
                path=[*scope.path, *path],
                kind=kindp,
                heading=nearest,
                text="",
                source_url=source_url,
                headings=[own_head, *inherited] if own_head else inherited,
            )
            drafts.append(d)
            by_path[path] = d
            para_heading[path] = own_head
            current, current_path = d, path
        current.text = body
        if current.kind == "rule" and _DEF_TEXT.match(body):
            current.kind = "definition"
        attach_to = current
    for d in drafts:
        d.as_of = as_of
    return drafts


# -- cross references ----------------------------------------------------------------------

_CHAIN = r"(?:\(\s*[A-Za-z0-9]{1,4}\s*\))+"
_PARA_REF = re.compile(
    r"\b(?:this\s+)?(?:sub)?paragraphs?\s+(?P<list>"
    + _CHAIN
    + r"(?:(?:\s*,\s*(?:and\s+|or\s+)?|\s+(?:and|or|through|to|and/or)\s+)(?:paragraph\s+)?"
    + _CHAIN
    + r")*)"
    r"(?:\s*,?\s*inclusive)?"
    r"(?:\s+of\s+(?:(?P<this>this\s+section)|§+\s*(?P<sec>\d+\.[\w\-()]+?)(?=[\s,;.]|$)(?:\s+of\s+this\s+(?:chapter|part))?))?",
    re.I,
)
_SEC_REF = re.compile(
    r"(?:§§?|\b(?P<t>\d+)\s+CFR\s+(?:§\s*)?)\s*(?P<sec>\d+\.\d+[a-z0-9\-]*(?:\([a-z0-9]{1,4}\)-\d+)?)(?P<chain>(?:\(\s*[A-Za-z0-9]{1,4}\s*\))*)",
)
_SEC_LIST_TAIL = re.compile(
    r"\s*(?:,|and|or|through)\s*(?:and\s+|or\s+)?(?P<sec>\d+\.\d+[a-z0-9\-]*)(?P<chain>(?:\([A-Za-z0-9]{1,4}\))*)"
)

# Securities Act of 1933 section n -> 15 U.S.C. 77(b..z); used for refs from Part 230.
_SA_SECTIONS = {str(n): f"77{chr(ord('a') + n - 1)}" for n in range(2, 27)}


class EcfrResolver(Resolver):
    def __init__(self, title: str, section: str, known=()):
        super().__init__(known)
        self.title = title
        self.section = section
        self.prefix = id_prefix(title, section)

    def _expand(self, chains: list[tuple[str, str]], prefix: str) -> list[str]:
        """chains: [(connector, '(b)(1)(ii)')]; later chains replace the tail of the previous."""
        out: list[str] = []
        prev: list[str] = []
        for conn, chain in chains:
            labs = [f"({x})" for x in re.findall(r"\(\s*([A-Za-z0-9]{1,4})\s*\)", chain)]
            cur = self._merge(prev, labs) if prev and labs else labs
            if conn == "through" and prev and cur and len(prev) == len(cur):
                out.extend(self._range(prefix, prev, cur))
            out.append(prefix + "".join(cur))
            prev = cur
        seen, res = set(), []
        for x in out:
            if x not in seen:
                seen.add(x)
                res.append(x)
        return res

    @staticmethod
    def _type(lab: str) -> set[str]:
        inner = lab.strip("()")
        return {t for t, _ in label_candidates(inner, False)} | (
            {"num"} if inner.isdigit() else set()
        )

    def _merge(self, prev: list[str], labs: list[str]) -> list[str]:
        t0 = self._type(labs[0])
        for k in range(len(prev) - 1, -1, -1):
            if self._type(prev[k]) & t0:
                return prev[:k] + labs
        return labs

    def _range(self, prefix: str, a: list[str], b: list[str]) -> list[str]:
        parent = prefix + "".join(a[:-1])
        sibs = sorted(
            (
                k
                for k in self.known
                if k.startswith(parent)
                and re.fullmatch(re.escape(parent) + r"\([A-Za-z0-9]{1,4}\)", k)
            ),
        )
        lo = label_candidates(a[-1].strip("()"), False)
        hi = label_candidates(b[-1].strip("()"), False)
        if not lo or not hi:
            return []
        t = lo[0][0]
        lo_o = lo[0][1]
        hi_o = next((o for tt, o in hi if tt == t), None)
        if hi_o is None:
            return []
        out = []
        for k in sibs:
            lab = k[len(parent) :].strip("()")
            for tt, o in label_candidates(lab, False):
                if tt == t and lo_o < o < hi_o:
                    out.append(k)
        return out

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits: list[RefHit] = []
        taken: list[tuple[int, int]] = []
        for m in _PARA_REF.finditer(text):
            sec = m.group("sec")
            prefix = id_prefix(self.title, sec.rstrip(".,")) if sec else self.prefix
            parts = re.split(
                r"(\s*,\s*(?:and\s+|or\s+)?|\s+(?:and|or|through|to|and/or)\s+)(?:paragraph\s+)?",
                m.group("list"),
            )
            chains = [("", parts[0])]
            for k in range(1, len(parts) - 1, 2):
                conn = parts[k].strip(" ,").strip()
                chains.append(("through" if conn in ("through", "to") else conn, parts[k + 1]))
            ids = self._expand(chains, prefix)
            hits.append(RefHit(m.start(), m.end(), tuple(ids)))
            taken.append(m.span())
        for m in _SEC_REF.finditer(text):
            if any(s <= m.start() < e for s, e in taken):
                continue
            title = m.group("t") or self.title
            ids = [
                id_prefix(title, m.group("sec"))
                + "".join(
                    f"({x})" for x in re.findall(r"\(\s*([A-Za-z0-9]{1,4})\s*\)", m.group("chain"))
                )
            ]
            end = m.end()
            while True:
                t = _SEC_LIST_TAIL.match(text, end)
                if not t or not m.group(0).startswith("§§"):
                    break
                ids.append(id_prefix(title, t.group("sec")) + t.group("chain"))
                end = t.end()
            hits.append(RefHit(m.start(), end, tuple(ids)))
        # Securities Act section refs from Regulation D / Rule 144 (Part 230).
        if self.section.startswith("230."):
            for m in re.finditer(
                r"\b[Ss]ection\s+(?P<n>\d{1,2})(?P<chain>(?:\([A-Za-z0-9]{1,4}\))*)\s+of\s+(?:the\s+)?(?:Securities\s+)?Act\b(?!\s+of\s+19(?:34|40))",
                text,
            ):
                usc = _SA_SECTIONS.get(m.group("n"))
                if usc:
                    hits.append(
                        RefHit(m.start(), m.end(), (f"uscode:15-USC-{usc}{m.group('chain')}",))
                    )
        hits.sort(key=lambda h: h.start)
        return hits


# -- fetching ------------------------------------------------------------------------------

_BULK_CACHE: dict[str, object] = {}


def _versions(fetcher, title: str, query: str) -> list[dict]:
    resp = fetcher.get(f"{VERSIONS_URL.format(title=title)}?{query}", accept="application/json")
    return json.loads(resp.content)["content_versions"]


def _bulk_xml(fetcher, title: str):
    url = BULK_URL.format(title=title)
    resp = fetcher.get(url, accept="application/xml")
    key = f"{url}|{resp.retrieved_at}"
    tree = _BULK_CACHE.get(key)
    if tree is None:
        tree = etree.fromstring(resp.content, etree.XMLParser(huge_tree=True, recover=True))
        _BULK_CACHE.clear()
        _BULK_CACHE[key] = tree
    return tree, resp


def _find_section(tree, section: str):
    for div in tree.iter("DIV8"):
        n = re.sub(r"^§+\s*", "", div.get("N", "")).strip()
        if n == section and div.get("TYPE") == "SECTION":
            return div
    return None


def _ingest_appendix(
    fetcher, title: str, part: str, label: str, as_of: date | None
) -> tuple[list[dict], DocMeta]:
    name = f"Appendix {label}"
    doc = f"{title} CFR Part {part} {name}"
    identifier = f"{name} to Part {part}"
    versions = [
        v
        for v in _versions(fetcher, title, f"part={part}")
        if v.get("type") == "appendix"
        and v.get("title") == title
        and v.get("part") == part
        and not v.get("subpart")
        and v.get("identifier") == identifier
    ]
    if not versions or any(not v.get("date") for v in versions):
        raise LookupError(f"missing eCFR appendix version date for {doc}")
    # Bulk XML has only today's text. Never pair it with an earlier or removed version.
    latest = max(v["date"] for v in versions)
    if any(v.get("removed") for v in versions if v["date"] == latest):
        raise LookupError(f"{doc} was removed on {latest}")
    if as_of is not None and as_of.isoformat() < latest:
        raise LookupError(f"{doc} as of {as_of}: only the current version ({latest}) is available")

    tree, resp = _bulk_xml(fetcher, title)
    matches = tree.xpath(
        "//*[@TYPE='PART' and @N=$part]/*[@TYPE='APPENDIX' and @N=$name]",
        part=part,
        name=name,
    )
    if len(matches) != 1:
        raise LookupError(f"expected one direct match for {doc} in eCFR XML, found {len(matches)}")
    div = matches[0]
    if not any(plain(flatten(p)) for p in div.iter("P", "FP")):
        raise LookupError(f"{doc} has no text paragraphs in eCFR XML")

    meta = DocMeta(
        source="ecfr",
        doc=doc,
        as_of=latest,
        retrieved_at=resp.retrieved_at,
        licence=LICENCE,
        notes=[f"content from {resp.final_url}"],
    )
    url = f"https://www.ecfr.gov/current/title-{title}/part-{part}/appendix-{quote(identifier)}"
    key = f"{part}-app{label}"
    drafts = segment_section(div, title, latest, url, root_key=key)
    return finalize(drafts, meta, EcfrResolver(title, key)), meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    if match := _APPENDIX_DOC.fullmatch(doc):
        title, part, label = match.groups()
        return _ingest_appendix(fetcher, title, part, label.upper(), as_of)

    title, section = parse_doc(doc)
    versions = [
        v for v in _versions(fetcher, title, f"section={section}") if v.get("identifier") == section
    ]
    if not versions:
        raise LookupError(f"eCFR has no versions for {doc}")
    dated = sorted({v["date"] for v in versions if not v.get("removed")})
    latest = dated[-1]
    want = latest
    if as_of is not None:
        eligible = [d for d in dated if d <= as_of.isoformat()]
        if not eligible:
            raise LookupError(f"{doc} did not exist on {as_of}")
        want = eligible[-1]
    full = FULL_URL.format(
        date=(as_of.isoformat() if as_of else latest), title=title, section=section
    )
    if fetcher.robots_allows(full):
        resp = fetcher.get(full, accept="application/xml")
        tree = etree.fromstring(resp.content, etree.XMLParser(huge_tree=True, recover=True))
        div = tree if tree.tag == "DIV8" else _find_section(tree, section)
        source_url = full
    else:
        if want != latest:
            raise LookupError(
                f"{doc} as of {as_of}: historical eCFR text needs /api/versioner/v1/full/, which "
                f"ecfr.gov robots.txt disallows; only the current version ({latest}) is available"
            )
        tree, resp = _bulk_xml(fetcher, title)
        div = _find_section(tree, section)
        source_url = SECTION_URL.format(title=title, section=section)
    if div is None:
        raise LookupError(f"section {section} not found in eCFR title {title} XML")
    meta = DocMeta(
        source="ecfr",
        doc=f"{title} CFR {section}",
        as_of=want,
        retrieved_at=resp.retrieved_at,
        licence=LICENCE,
        notes=[f"content from {resp.final_url}"],
    )
    return parse_section(div, title, want, source_url, meta), meta


def parse_section(div, title: str, as_of: str, source_url: str, meta: DocMeta) -> list[dict]:
    section = re.sub(r"^§+\s*", "", div.get("N", "")).strip()
    drafts = segment_section(div, title, as_of, source_url)
    return finalize(drafts, meta, EcfrResolver(title, section))


def parse_section_xml(
    xml: bytes | str,
    title: str,
    as_of: str,
    source_url: str = "",
    retrieved_at: str = "1970-01-01T00:00:00Z",
) -> list[dict]:
    """Offline entry point used by tests: parse a saved ``<DIV8>`` section."""
    if isinstance(xml, str):
        xml = xml.encode("utf-8")
    div = etree.fromstring(xml, etree.XMLParser(recover=True))
    if div.tag != "DIV8":
        div = _find_section(div, "") or next(div.iter("DIV8"))
    section = re.sub(r"^§+\s*", "", div.get("N", "")).strip()
    meta = DocMeta(
        source="ecfr",
        doc=f"{title} CFR {section}",
        as_of=as_of,
        retrieved_at=retrieved_at,
        licence=LICENCE,
    )
    return parse_section(
        div, title, as_of, source_url or SECTION_URL.format(title=title, section=section), meta
    )
