"""The published JSON Schemas in ``schema/`` match what lexcore emits (issue #77, step 1).

``index/registry.json`` is the golden file: the Lean job in CI re-exports it with
``lexcore registry --export`` and fails if it differs from the committed copy, so validating the
committed file validates the real export. The Lean emitters themselves (``Observation.toJson``,
``#export_registry``, ``Verdict.tag``, ``FindingKind.tag``) are read as text and held against the
schemas, so a field or verdict added or removed on either side fails here until both agree.

lexcore takes no runtime dependencies for this (ADR 0001), and the dev group has no JSON Schema
library, so ``validate`` below is a small checker for the draft 2020-12 keywords the schemas use.
``test_schemas_use_only_checked_keywords`` makes sure no other keyword is silently ignored.
"""

from __future__ import annotations

import copy
import json
import re

import pytest

from lexcore import registry

from .conftest import REPO

SCHEMA_DIR = REPO / "schema"
REGISTRY_SCHEMA = SCHEMA_DIR / "lexcore-registry-1.schema.json"
VERDICT_SCHEMA = SCHEMA_DIR / "lexcore-verdict-1.schema.json"
DRAFT = "https://json-schema.org/draft/2020-12/schema"

_ANNOTATIONS = {"$schema", "$id", "$comment", "title", "description", "$defs"}
_ASSERTIONS = {
    "$ref",
    "type",
    "const",
    "enum",
    "pattern",
    "minLength",
    "required",
    "properties",
    "additionalProperties",
    "items",
}
_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
}


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve(root: dict, ref: str) -> dict:
    assert ref.startswith("#/"), f"only local $ref is supported: {ref}"
    node = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def validate(instance, schema: dict, root: dict | None = None, at: str = "$") -> list[str]:
    """Errors (JSON-path, message) of ``instance`` against ``schema``; empty when it is valid."""
    root = root if root is not None else schema
    errs: list[str] = []
    if "$ref" in schema:
        errs += validate(instance, _resolve(root, schema["$ref"]), root, at)
    if "type" in schema:
        py = _TYPES[schema["type"]]
        if not isinstance(instance, py) or (py is not bool and isinstance(instance, bool)):
            return [*errs, f"{at}: expected {schema['type']}, got {type(instance).__name__}"]
    if "const" in schema and instance != schema["const"]:
        errs.append(f"{at}: expected {schema['const']!r}, got {instance!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errs.append(f"{at}: {instance!r} is not one of {schema['enum']}")
    if isinstance(instance, str):
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errs.append(f"{at}: {instance!r} does not match {schema['pattern']}")
        if len(instance) < schema.get("minLength", 0):
            errs.append(f"{at}: shorter than {schema['minLength']}")
    if isinstance(instance, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in instance:
                errs.append(f"{at}: missing field {key!r}")
        for key, value in instance.items():
            if key in props:
                errs += validate(value, props[key], root, f"{at}.{key}")
            elif schema.get("additionalProperties", True) is False:
                errs.append(f"{at}: field {key!r} is not in the schema")
    if isinstance(instance, list) and "items" in schema:
        for i, item in enumerate(instance):
            errs += validate(item, schema["items"], root, f"{at}[{i}]")
    return errs


def _keywords(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            if key in ("properties", "$defs"):
                for sub in value.values():
                    yield from _keywords(sub)
            elif key in ("items", "additionalProperties") and isinstance(value, dict):
                yield from _keywords(value)


@pytest.mark.parametrize("path", [REGISTRY_SCHEMA, VERDICT_SCHEMA], ids=lambda p: p.name)
def test_schemas_use_only_checked_keywords(path):
    schema = _load(path)
    assert schema["$schema"] == DRAFT
    assert schema["$id"].endswith(f"/schema/{path.name}")
    assert set(_keywords(schema)) <= _ANNOTATIONS | _ASSERTIONS


def _object_fields(schema: dict) -> dict[str, set[str]]:
    """``{object name: its field set}`` for the top level and every object in ``$defs``."""
    out = {"(top)": set(schema["properties"])}
    for name, d in schema["$defs"].items():
        if d.get("type") == "object":
            assert d["additionalProperties"] is False, f"{name} must be closed"
            assert set(d["required"]) == set(d["properties"]), f"{name}: every field is emitted"
            out[name] = set(d["properties"])
    return out


# --- registry ------------------------------------------------------------------------------


def test_committed_registry_validates():
    assert validate(_load(REPO / registry.REGISTRY), _load(REGISTRY_SCHEMA)) == []


def test_empty_registry_fallback_validates():
    # registry.load's answer when index/registry.json is absent
    assert validate({"schema": "lexcore-registry/1", "modules": []}, _load(REGISTRY_SCHEMA)) == []


def test_registry_fields_present_are_exactly_the_schema_fields():
    """Every field the schema names occurs in the real registry, and nothing else does."""
    reg = _load(REPO / registry.REGISTRY)
    seen: dict[str, set[str]] = {"(top)": set(reg)}
    for m in reg["modules"]:
        seen.setdefault("module", set()).update(m)
        for c in m["citations"]:
            seen.setdefault("citation", set()).update(c)
        for o in m["observations"]:
            seen.setdefault("observation", set()).update(o)
            for a in o["alternatives"]:
                seen.setdefault("alternative", set()).update(a)
    assert seen == _object_fields(_load(REGISTRY_SCHEMA))


def _lean_block(path, start: str) -> str:
    text = path.read_text(encoding="utf-8")
    i = text.index(start)
    j = text.find("\n\n", i)
    return text[i : j if j != -1 else len(text)]


def _json_keys(block: str) -> set[str]:
    return set(re.findall(r'\("([a-z0-9_]+)",', block))


def test_lean_emitters_write_exactly_the_schema_fields():
    obs_lean = REPO / "Lexcore" / "Observation.lean"
    fields = _object_fields(_load(REGISTRY_SCHEMA))
    observation = _json_keys(_lean_block(obs_lean, "def Observation.toJson"))
    assert observation == fields["observation"] | fields["alternative"]
    export = _lean_block(obs_lean, "def elabExportRegistry")
    assert _json_keys(export) == fields["(top)"] | fields["module"] | fields["citation"]
    assert '("schema", jstr "lexcore-registry/1")' in export


def test_observation_kinds_agree_with_lean_and_python():
    lean = _lean_block(REPO / "Lexcore" / "Observation.lean", "def ObservationKind.tag")
    tags = set(re.findall(r'=> "([^"]+)"', lean))
    schema = _load(REGISTRY_SCHEMA)["$defs"]["observation"]["properties"]["kind"]["enum"]
    assert tags == set(schema) == registry.KINDS


def _mutated(mutate):
    reg = copy.deepcopy(_load(REPO / registry.REGISTRY))
    mutate(reg)
    return validate(reg, _load(REGISTRY_SCHEMA))


def _first_observation(reg):
    return next(o for m in reg["modules"] for o in m["observations"] if o["alternatives"])


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda r: r.update(schema="lexcore-registry/2"), "expected 'lexcore-registry/1'"),
        (lambda r: r["modules"][0].update(extra=1), "field 'extra' is not in the schema"),
        (lambda r: r["modules"][0]["citations"][0].pop("decl"), "missing field 'decl'"),
        (lambda r: _first_observation(r).update(source_url="x"), "'source_url' is not in"),
        (lambda r: _first_observation(r).pop("affects"), "missing field 'affects'"),
        (lambda r: _first_observation(r).update(kind="carveout"), "is not one of"),
        (lambda r: _first_observation(r).update(sha256="ABC"), "does not match"),
        (lambda r: _first_observation(r).update(quote=""), "shorter than 1"),
        (lambda r: _first_observation(r)["alternatives"][0].pop("reading"), "'reading'"),
        (lambda r: _first_observation(r).update(affects="x"), "expected array"),
    ],
)
def test_schema_rejects_drift(mutate, message):
    errs = _mutated(mutate)
    assert errs and any(message in e for e in errs), errs


# --- verdicts ------------------------------------------------------------------------------


def _lean_tags(name: str) -> list[str]:
    block = _lean_block(REPO / "Lexcore" / "Core.lean", f"def {name}.tag")
    return re.findall(r'=> "([^"]+)"', block)


def _lean_constructors(name: str) -> list[str]:
    text = (REPO / "Lexcore" / "Core.lean").read_text(encoding="utf-8")
    body = re.search(rf"inductive {name} where\n((?:\s+\|.*\n)+)", text)
    assert body, name
    return re.findall(r"\|\s*(\w+)", body.group(1))


def test_verdicts_agree_with_lean():
    defs = _load(VERDICT_SCHEMA)["$defs"]
    assert _lean_tags("Verdict") == defs["verdict"]["enum"]
    assert len(_lean_constructors("Verdict")) == len(defs["verdict"]["enum"])
    assert _lean_tags("FindingKind") == defs["finding_kind"]["enum"]
    assert len(_lean_constructors("FindingKind")) == len(defs["finding_kind"]["enum"])


def test_verdicts_are_the_ones_semantics_md_names():
    text = (REPO / "SEMANTICS.md").read_text(encoding="utf-8")
    for v in _load(VERDICT_SCHEMA)["$defs"]["verdict"]["enum"]:
        assert f"`{v}`" in text, v


@pytest.mark.parametrize("value", ["compliant", "violation", "escalate", "not_applicable"])
def test_verdict_schema_accepts_each_verdict(value):
    assert validate(value, _load(VERDICT_SCHEMA)) == []


@pytest.mark.parametrize("value", ["notApplicable", "non_compliant", "unknown", "", None, True])
def test_verdict_schema_rejects_anything_else(value):
    assert validate(value, _load(VERDICT_SCHEMA))
