# Evaluating a formalisation on a JSON facts file

`lexcore eval` runs any formalisation's `pack` on a JSON facts file. The verdict is computed by the
module's Lean code (`Pack.verdict` in `Lexcore/Core.lean`) through the shared `Lexcore.Eval`
module, so every formalisation has one evaluator and one output shape.

## Usage

From the repository root, after `lake build`:

```bash
uv run lexcore eval <module> --facts <facts.json> [--text]
```

`<module>` is a module name in `index/registry.json`, for example `Lexcore.EU.MiFID2.Art16_7`.
An unknown module is an input error (exit `2`). The command needs `lake` on `PATH`; when it is
missing it exits `2` with a one-line message and installs nothing.

For the MiFID II Article 16(7) pack:

```bash
uv run lexcore eval Lexcore.EU.MiFID2.Art16_7 --facts docs/integrations/mifid2-art16-7.example.json
```

## Facts file

One flat JSON object keyed by fact name (the `name` of each entry in the module's `facts`).
Booleans take `true` or `false`, int facts an integer, enum facts a number in `0 … card-1`.

* A fact **absent** from the object, or `null`, stays unknown. Unknown facts are listed in
  `unknown_facts`; they are never filled with defaults.
* An **unknown key** is rejected (exit `2`) so a typo cannot read as unknown.
* A UTF-8 byte-order mark is accepted.

## Output

A JSON report on stdout, the same shape as `scripts/EvalMiFID2Art16_7.lean --json`:

```json
{
  "pack": "eu-mifid2-art16-7",
  "verdict": "compliant",
  "rules": [{"id": "eu.mifid2.art16_7.recording", "fires": "no"}],
  "unknown_facts": []
}
```

`rules` lists every rule of the pack with its three-valued `Tri` value (`yes`, `no`, `unknown`).
`--text` prints the rule-by-rule form instead:

```text
pack: eu-mifid2-art16-7
verdict: compliant
rule eu.mifid2.art16_7.recording: no
...
```

| exit code | meaning |
|---|---|
| `0` | `compliant`, or `not_applicable` because the pack's scope is false |
| `1` | `violation`: a binding rule fires on the known facts |
| `2` | input error: bad usage, unreadable file, invalid JSON, unknown module, unknown fact key, wrong value type, or `lake` not on `PATH` |
| `3` | `escalate`: at least one rule needs a fact that is unknown |

A known violation is still `violation` when another fact is unknown.

## How it runs

`lexcore eval` writes a temporary Lean runner that imports `Lexcore.Eval` and the module and calls
`Lexcore.Eval.run <module>.pack` with the arguments, runs it with
`lake env lean --run <runner> [--json|--text] <facts file>` from the repository root, and removes
the runner. It makes no network calls.

`scripts/EvalMiFID2Art16_7.lean` is a thin wrapper over the same `Lexcore.Eval.run`, so it and
`lexcore eval` cannot disagree. From Lean, the pieces are `Lexcore.Eval.parseFacts`,
`reportJson`, `reportText` and `run`.
