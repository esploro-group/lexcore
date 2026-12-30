---
name: lexcore-formalise
description: Formalise a financial-regulation provision in Lexcore's Lean 4 library (Lexcore/<JUR>/...): pin citations by sha256, write an observation for every interpretive choice, prove fail-closed theorems, add worked examples. Use when asked to formalise a section, article or rule (FSMA, MiCA, Rule 144, Bank Act, CFR), add or fix a lexcore formalisation or Lean module, add an observation, exception or worked example.
---

# Author a formalisation (contributors, inside a lexcore checkout)

The rules are in `FORMALISATION.md` and `AGENTS.md` at the repository root; read both before
you start and follow them over anything here. The worked example is `Lexcore/UK/FSMA/S21.lean`:
copy its structure. This skill is the order of work.

## 1. Read before writing

- Confirm every provision you need is in the corpus (`get_provision`, or
  `uv run lexcore show <id> --json`). If one is missing, stop: ingesting it is a separate pull
  request (`python -m lexcore.ingest`), never hand-typed text.
- Read the whole provision, its sub-provisions and the definitions it uses. Call
  `list_observations` on neighbouring provisions to reuse existing readings.
- List every interpretive choice before coding. Each becomes an `@[observation]`; the kinds and
  when each is required are in FORMALISATION.md section 4.

## 2. Write the module

Follow FORMALISATION.md section 3, in order: module docstring (source, `as_of`, licence, what is
and is not formalised); `@[citations]` with `pin <Doc>.<name> "<sha256>"`, the Lean name and
hash copied from `lexcore show`; three-valued facts with docstrings citing their provision; the
model in `Lexcore.Core` terms; observations; provenance theorems; semantic theorems; worked
examples by `decide`. Import the module from `Lexcore.lean`.

## 3. Account for every exception

Run the `lexcore-check-coverage` skill (or `check_marker_coverage`) on your module after
`lake build` and `uv run lexcore registry --export`. Every marker is covered, or recorded as a
`scope` observation explaining why it is out of the model.

## 4. Prove and check

- Proofs: provenance by `decide`, exemptions never violate, fail-closed (`compliant` needs a
  known basis), and examples reaching `violation`, `escalate` and `compliant`. No `sorry`,
  `admit`, `native_decide`, `axiom` or `implemented_by`. Use lean-lsp-mcp for goals and
  diagnostics if it is configured (AGENTS.md).
- Run the checks in AGENTS.md "Checks before you hand back work". All must pass; commit the
  regenerated `index/registry.json`.

## 5. Hand back

Summarise what is formalised and what is not, list the observations by id and kind, and paste
the output of the axiom audit and `lexcore registry --check`. Say plainly that the module is a
reading of the text without legal review.

Never edit `corpus/`, `Lexcore/Corpus/` or `index/registry.json` by hand, and never re-pin a hash
to make the build pass.
