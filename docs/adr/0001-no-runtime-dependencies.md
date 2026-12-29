# ADR 0001: No runtime dependencies

- Status: Accepted (current position, not a permanent commitment)
- Date: 2026-12-29
- Issue: [#58](https://github.com/esploro-group/lexcore/issues/58)
- Rationale: [Dependencies (Mathlib, Batteries) and linters](../ecosystem/dependencies-linters.md)

## Context

Projects that require lexcore inherit every dependency in lexcore's root `lakefile.toml`.
Mathlib would add about 1 GB to download and 8 GB on disk, use CI cache space, force its monthly
toolchain cadence on consumers, and introduce name clashes. Batteries is smaller but would still
couple consumers to its toolchain cadence. lexcore's semantics need only core Lean.

## Decision

lexcore's current position is that its root `lakefile.toml` has no `[[require]]` entries and the
`Lexcore` library uses core Lean only. This is the position today, not a promise for all time.

Nested tooling packages (`docbuild/`, `lint/`, `blueprint/`, `site/`) may depend on Mathlib,
Batteries or other tools. They sit outside the root package consumers require, so their
dependencies are not inherited.

## What this protects

- Downstream install size and CI cache use.
- Consumers' choice of Lean toolchain cadence.
- A smaller namespace surface without Mathlib/Batteries name clashes.
- Cheap combination with core-only Lean law projects such as lean-us-law and lean-cn-law.

## Enforcement

`tests/test_runtime_dependencies.py` reads only the root `lakefile.toml` and fails CI if it gains
a `[[require]]` table. Nested tooling Lakefiles are exempt. A deliberate root dependency must
supersede this ADR and update the guard together.

## Revisit trigger

If a formalisation needs real-number lemmas or another library, first consider a separate package
(for example `lexcore-analysis`) that depends on lexcore and that library. If a root dependency
is still justified, the ADR and CI guard must be updated explicitly.
