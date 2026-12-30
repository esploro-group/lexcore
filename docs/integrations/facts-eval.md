# Evaluating a formalisation on a facts file

`lexcore eval` runs a module's `pack` on facts you supply as JSON and prints the verdict its
compiled Lean code computes (`Pack.verdict` in `Lexcore/Core.lean`). No verdict is
re-implemented in Python.

## Usage

```bash
uv run lexcore eval <Module> --facts facts.json
```

`<Module>` is a formalisation in `index/registry.json`, for example
`Lexcore.EU.MiFID2.Art16_7`. The command writes a one-line Lean runner that imports the module,
builds the `Env` with `Lexcore.Eval.envOfJson` and prints `Lexcore.Eval.report` as JSON:

```json
{"verdict":"compliant","findings":[],"unapproved":[]}
```

* `verdict` is `compliant`, `violation`, `escalate` or `not_applicable`.
* `findings` lists every rule that fired: `violation` when its `applies` and `violated` are both
  `yes`, `escalate` when either is `unknown`.
* `unapproved` lists rules that block `compliant` only because they are not `approved` yet.

Exit code 0 when a verdict was printed; 2 for a facts file that is not JSON, is not an object,
names a fact the module does not declare, or gives a value of the wrong type.

## The facts file

A JSON object keyed by the fact names of the module's `facts : List FactDecl` (for example
`communication.recorded`). Boolean facts take `true` or `false`, int facts an integer, enum facts
a number in `0 … card-1`. **A fact left out is unknown** — that is the three-valued behaviour the
rules are built on, and it is how a partial file produces `escalate`. An unknown key is an error
so a typo cannot silently read as unknown.

For `Lexcore.EU.MiFID2.Art16_7`, a compliant firm looks like:

```json
{
  "firm.is_investment_firm": true,
  "communication.is_telephone_or_electronic": true,
  "communication.relates_to_covered_service": true,
  "communication.on_firm_equipment": true,
  "communication.recorded": true,
  "firm.clients_notified": true,
  "firm.telephone_service_provided": false,
  "order.through_other_channel": true,
  "communication.in_durable_medium": true,
  "communication.on_private_equipment": false,
  "client.requested_records": false,
  "authority.requested_extension": false,
  "record.needed": false,
  "record.deletion_suspended": false,
  "record.retention_months_kept": 60
}
```

The fact names and what each models are in the module's own docstrings; `lexcore observations
Lexcore.EU.MiFID2` lists the interpretive choices behind them.

## How it runs

`lexcore eval` writes a temporary `.lexcore-eval.lean` in the repository root, runs
`lake env lean --run .lexcore-eval.lean <facts.json>` and removes the file. It needs the library
built (`lake build`) and `lake` on `PATH` or at `~/.elan/bin/lake`.

## From Lean directly

`Lexcore.Eval` exposes the pieces:

```lean
Lexcore.Eval.envOfJson : Pack → Lean.Json → Except String Env
Lexcore.Eval.report    : Pack → Env → Lean.Json
```
