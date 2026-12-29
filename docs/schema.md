# JSON schemas: the registry and verdicts

lexcore publishes two JSON Schemas (draft 2020-12) in [`schema/`](../schema/):

| file | describes | format name |
|---|---|---|
| [`lexcore-registry-1.schema.json`](../schema/lexcore-registry-1.schema.json) | `index/registry.json`: what each Lean module pins and the observations it records | `lexcore-registry/1` |
| [`lexcore-verdict-1.schema.json`](../schema/lexcore-verdict-1.schema.json) | the pack verdicts and rule finding kinds of [SEMANTICS.md](../SEMANTICS.md) | `lexcore-verdict/1` |

They describe what lexcore emits today, and they are the base for the other exports planned in
[#77](https://github.com/esploro-group/lexcore/issues/77) (Akoma Ntoso references, OpenFisca
parameters, Catala scopes). See "Export paths" in [legal-interop.md](ecosystem/legal-interop.md).

The corpus row and the corpus manifest have their own formats, defined in SEMANTICS.md. These two
schemas do not cover them.

## The registry (`lexcore-registry/1`)

`index/registry.json` is written by Lean (`#export_registry` in `Lexcore/Observation.lean`) when
`lexcore registry --export` runs, then re-indented with sorted keys. It is committed, and it ships
in the wheel, so tools without Lean can read it. CI re-exports it and fails if the committed copy
is stale. `lexcore registry --check` checks it against the corpus.

```json
{
  "schema": "lexcore-registry/1",
  "modules": [
    {
      "module": "Lexcore.UK.FSMA.S21",
      "citations": [
        {"decl": "...", "id": "legislation-uk:ukpga/2000/8/section/21(3)",
         "sha256": "<64 hex>", "provision_sha256": "<64 hex>"}
      ],
      "observations": [
        {"decl": "...", "id": "uk.fsma.s21.territorial-limit", "kind": "scope",
         "provision": "legislation-uk:ukpga/2000/8/section/21(3)",
         "sha256": "<64 hex>", "provision_sha256": "<64 hex>",
         "quote": "...", "interpretation": "...",
         "alternatives": [{"reading": "...", "rejected_because": "..."}],
         "effect": "...", "affects": ["Lexcore.UK.FSMA.S21...."]}
      ]
    }
  ]
}
```

Every field is always present. Lists may be empty.

| object | field | meaning |
|---|---|---|
| top | `schema` | Always `lexcore-registry/1`. Readers must reject any other value. |
| top | `modules` | One entry per Lean module that declares citations or observations, sorted by module name. |
| module | `module` | The Lean module, for example `Lexcore.UK.FSMA.S21`. |
| module | `citations` | Every pin in the module's `@[citations]` lists. |
| module | `observations` | Every `@[observation]` in the module. |
| citation | `decl` | The `@[citations]` declaration that lists the pin. |
| citation | `id` | The pinned provision's corpus id. |
| citation | `sha256` | The hash the formaliser wrote in the pin (a literal in the Lean source). |
| citation | `provision_sha256` | The provision's corpus hash when the registry was exported. |
| observation | `decl` | The Lean declaration tagged `@[observation]`. |
| observation | `id` | Stable slug, unique across the registry. |
| observation | `kind` | One of `ambiguity`, `carve-out`, `cross-reference`, `definition-dependency`, `discretion`, `temporal`, `scope`, `translation` (see [FORMALISATION.md](../FORMALISATION.md)). |
| observation | `provision` | The corpus id of the provision the observation rests on. |
| observation | `sha256` | The hash the formaliser read (a literal in the Lean source). |
| observation | `provision_sha256` | The provision's corpus hash at export time. |
| observation | `quote` | Verbatim words of the provision, a whitespace-normalised substring of its text. |
| observation | `interpretation` | The reading the formalisation adopts. |
| observation | `alternatives` | Readings considered and rejected: `reading` and `rejected_because`. |
| observation | `effect` | What the choice does to the formal model. |
| observation | `affects` | Lean declarations whose definition the choice shapes. |

Hashes are 64 lowercase hex digits. A hash of a text provision covers its whitespace-normalised
text. A hash of a container provision is derived from its children (SEMANTICS.md, "Container
provisions"). In a registry that passes `lexcore registry --check`, `sha256` equals
`provision_sha256`, and both equal the provision's current corpus hash. Two fields are kept so
that a stale pin shows both the hash the formaliser read and the hash the corpus now has.

The schema checks the shape of the file. It does not check the corpus. Hash agreement,
verbatim quotes and unique observation ids are checked by `lexcore registry --check`. The rule
that an `ambiguity` or `translation` observation has at least one alternative is checked in Lean
(`Observation.wf`).

## Verdicts (`lexcore-verdict/1`)

A pack gives one of four verdicts on an input. A rule gives a finding of one of two kinds, or no
finding. The strings are the ones `Verdict.tag` and `FindingKind.tag` give in `Lexcore/Core.lean`.
[SEMANTICS.md](../SEMANTICS.md) defines the semantics, and the Lean model proves its properties
(`Lexcore/Theorems.lean`).

| verdict | meaning |
|---|---|
| `compliant` | Scope is `yes`. No rule fires or might fire. When `require_approved` holds, every rule that might apply is approved. |
| `violation` | Scope is `yes`, and an approved rule fires definitely. When the pack does not require approval, any rule that fires definitely is enough. |
| `escalate` | Scope is `unknown`. Or a rule's firing is `unknown` (an unknown fact, a marked exception or an escalated delegated pack). Or a non-approved rule might apply. A person must decide. |
| `not_applicable` | Scope is definitely `no`. It is not `compliant`, and an API must not let a caller read it as `compliant`. |

| finding kind | meaning |
|---|---|
| `violation` | The rule fires: `applies ∧ violated ∧ ¬(any exception)` is `yes` under Kleene logic. |
| `escalate` | The same formula is `unknown`. |

A rule whose formula is `no` has no finding. An unknown fact never leads to `compliant`: lexcore
fails closed.

lexcore defines the verdict vocabulary and its meaning. It does not write a decision document of
its own. Tools that evaluate packs and write decisions as JSON, such as carveout, should use these
strings for the verdict and finding kind. They can refer to them as
`lexcore-verdict-1.schema.json#/$defs/verdict` and `#/$defs/finding_kind`.

## Versioning and compatibility

- The format name carries a major version (`lexcore-registry/1`, `lexcore-verdict/1`), and so
  does the schema file name. Within a major version the field set, the field types and the value
  sets (observation kinds, verdicts, finding kinds) do not change.
- Any change to them is a new major version. That covers adding, removing or renaming a field,
  changing a type, and adding or removing an observation kind, verdict or finding kind. A new
  major version gets a new schema file and a CHANGELOG entry. The registry's `schema` string
  changes with it. The previous schema file stays in `schema/` for at least one minor release.
- Changes that do not alter what validates keep the version. That covers wording of
  descriptions and new documentation.
- Readers should check the `schema` string and reject a major version they do not know.
- The schemas are closed (`additionalProperties: false`). `tests/test_schema.py` validates the
  committed registry against its schema, and holds the Lean emitters and `Verdict.tag` against
  the schemas. A field or value added or removed on either side fails the tests until both
  agree.

The schemas are checked in tests by a small in-repository checker, not a JSON Schema library, so
lexcore keeps no extra dependencies ([ADR 0001](adr/0001-no-runtime-dependencies.md)). Any draft
2020-12 validator can also use them.
