# Dependencies (Mathlib, Batteries) and linters

_Checked 2026-12-29._

Recorded as [ADR 0001](../adr/0001-no-runtime-dependencies.md). The root-lakefile guard is
`tests/test_runtime_dependencies.py`; nested tooling packages remain exempt.

## Decision: no Mathlib, and no runtime Batteries either. lexcore stays core-only.

### Why not Mathlib

| Cost | Evidence |
|---|---|
| Size of the first fetch for every downstream user | `lake exe cache get` downloaded about 1 GB and unpacked to about 8 GB on disk, taking 83 to 123 s ([autoform-bot measurement](https://github.com/facebookresearch/autoform-bot/pull/530)). Even a selective fetch is about 2.4 GiB ([MorleyCategoricity PR #20](https://github.com/NoneMore/MorleyCategoricityTheorem/pull/20)). |
| CI cache pressure | Caching `.lake` with Mathlib comes to about 2.4 GB per cache, enough to fill a repo's Actions cache quota ([CoursIA #18185](https://github.com/jsboige/CoursIA/issues/18185)). |
| Toolchain lock-step | A Mathlib dependency means lexcore's toolchain must equal Mathlib's, and so must every consumer's. Mathlib moves every month, often to release candidates ([tags and branches](https://leanprover-community.github.io/contribute/tags_and_branches.html)). Compliance users want to pin and stay put. |
| Name clashes | Batteries and Mathlib have clashed on names (e.g. `Char.isAscii`) ([downstream-lean4 PR #225](https://github.com/leanprover/downstream-lean4/pull/225)). Every extra dependency multiplies this for consumers. |

**What Mathlib would buy:** real analysis, finance-style arithmetic (`Rat`/`Real` lemmas), order theory and `Finset` big operators. lexcore's semantics are three-valued conditions, integer and enum comparisons, and rule verdicts (see carveout's `Carveout/Core.lean`, which lexcore's core derives from). Core Lean covers all of this: `Int`, `Nat`, `List`, `Std` hash maps, `decide`, `omega`, `grind`, `bv_decide`. Monetary thresholds can be `Int` minor units, or a small decimal type in lexcore.

**Peer evidence.** The two largest Lean law formalisations take the same approach. lexifina/lean-us-law is "Lean 4.35, core only. No sorry, no axioms beyond Lean's standard ones, no native_decide" ([repo](https://github.com/lexifina/lean-us-law)). lean-cn-law is on Lean 4.36.0 with "zero external math library dependencies" ([repo](https://github.com/lean-cn-law/lean-cn-law)). Staying core-only keeps lexcore cheap to combine with them.

**Revisit if** someone needs to prove a quantitative property that depends on real-number lemmas, for example a capital-ratio formula. Put that work in a **separate package** (say `lexcore-analysis`) that depends on both lexcore and Mathlib, so the core stays light.

### Batteries

Batteries is small, and it builds in seconds incrementally ([downstream-lean4 report](https://github.com/leanprover/downstream-lean4/pull/133)). It gives two things lexcore would use:
- the environment-linter driver `batteries/runLinter`, which runs the `docBlame`, `simpNF`, `unusedArguments`, `dupNamespace`, `defLemma` and `checkType` checks ([Batteries.Tactic.Lint](https://leanprover-community.github.io/mathlib4_docs/Batteries/Tactic/Lint/Basic.html), [Mathlib wiki](https://github.com/leanprover-community/mathlib4/wiki/Setting-up-linting-and-testing-for-your-Lean-project));
- `lake exe mk_all --check`, which lean-action's `mk_all-check` calls to confirm every file is imported from the root ([lean-action](https://github.com/leanprover/lean-action)).

A runtime `require` of Batteries would still force its toolchain cadence on consumers. **Implemented as a nested package:** `lint/` requires lexcore by path plus Batteries `v4.37.0`, with the resolved revision pinned in `lint/lake-manifest.json`. `lake lint` runs Batteries' `runLinter` over `Lexcore`; the root manifest remains unchanged. Downstream users never see Batteries. Replace `mk_all` with a 20-line check in the Python CLI (every `.lean` under `Lexcore/` is imported from `Lexcore.lean`).

## Linters and style

- **Core Lean linters**, which have no dependency: `linter.unusedVariables` (on by default), `linter.missingDocs` (enabled for `Lexcore` through the root `[leanOptions]`), `linter.deprecated`. The pre-existing backlog is isolated to 19 legacy modules with an explicit file-level opt-out; every other module, including new modules, is checked.
- **Batteries env linters**, via the nested tooling package: `lake lint` from `lint/` with `lintDriver = "batteries/runLinter"`. `lint/scripts/nolints.json` records the existing 401-finding `docBlame` baseline; new findings fail CI ([sp1-lean PR #19](https://github.com/dtumad/sp1-lean/pull/19)).
- **Mathlib style linters** (`linter.style.*`, `weak.linter.mathlibStandardSet`) live in Mathlib, so they are not available without it. Trail of Bits advises against enabling the full set in downstream projects anyway ([guidance](https://trailofbits.com/skills/writing-lean-proofs/), [Mathlib.Tactic.Linter.Style](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Tactic/Linter/Style.html)). Follow the **Mathlib naming conventions** by hand: `UpperCamelCase` types, `lowerCamelCase` defs, `snake_case` theorems. The Python CLI can check the headers lexcore cares about: module docstring, source citation and hash line.
- **Trust checks** (lexcore's selling point):
  - lean-action's `axiom-audit` uses the same allow-list as `scripts/AuditAxioms.lean`: `propext`, `Classical.choice`, `Quot.sound`. Ban `sorryAx` and any `native_decide` (`Lean.ofReduceBool`).
  - lean-action's `leanchecker` and `nanoda` inputs replay the environment through the reference checker and an independent kernel ([lean-action](https://github.com/leanprover/lean-action)); CI fails if `nanoda-status` is empty so deprecation cannot silently skip the check.
  - The FRO plans a `lake check` command with `--paranoid` mode, which checks with every kernel shipped with Lean ([Y4-1 roadmap](https://lean-lang.org/fro/roadmap/y4-1/)). Adopt it when it ships.
