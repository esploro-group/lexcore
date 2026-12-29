# lexcore in the Lean ecosystem: roadmap

_Written 2026-12-16. Each area doc cites its sources, and every status was checked on the web on that date. Lean ships monthly, so re-check anything here that is more than a month old before relying on it._

lexcore should become the library people `require` when they need financial regulation in Lean. To get there it has to be cheap to depend on, easy to find, documented to Lean-community standards, current with Lean releases, and connected to the wider rules-as-code and AI-for-Lean worlds. This page is the plan. The work is tracked in the [issue tracker](https://github.com/esploro-group/lexcore/issues?q=is%3Aissue+label%3Aecosystem), under the `ecosystem` label, and contributions to any item are welcome (see [CONTRIBUTING.md](../../CONTRIBUTING.md)).

## Area docs

| Doc | Covers |
|---|---|
| [lake-reservoir.md](lake-reservoir.md) | Lake metadata, Reservoir criteria, naming, versioning, licence |
| [dependencies-linters.md](dependencies-linters.md) | Mathlib vs Batteries vs core-only, linters, trust checks |
| [docs-docgen-verso.md](docs-docgen-verso.md) | doc-gen4 API docs, Verso guide and site |
| [blueprint.md](blueprint.md) | Per-jurisdiction dependency-graph plan (Verso Blueprint) |
| [ci-toolchain.md](ci-toolchain.md) | lean-action, toolchain bump cadence, bump bot |
| [discoverability-community.md](discoverability-community.md) | Loogle, LeanSearch, Lean Finder, LeanExplore, Lean Zulip, community lists |
| [legal-interop.md](legal-interop.md) | Catala, OpenFisca, Blawx, Akoma Ntoso, LegalRuleML, Lean law projects |
| [lean-us-law-crosswalk.md](lean-us-law-crosswalk.md) | Identifier and subdivision-path crosswalk with lean-us-law for the pinned 17 CFR sections |
| [lean-us-law-hashes.md](lean-us-law-hashes.md) | eCFR versioner XML hash verification at lexcore's `as_of` and lean-us-law's edition date |
| [ai-agents.md](ai-agents.md) | Lean Beam, lean-lsp-mcp, REPL/Kimina/LeanInteract, Pantograph, LeanDojo-v2, benchmark design |
| [fro-programmes.md](fro-programmes.md) | Lean FRO roadmap items and events that affect lexcore |

## Top decisions

1. **No Mathlib. Keep lexcore core-only, with no runtime dependencies at all.** Mathlib costs every consumer about 1 GB to download and about 8 GB on disk, and ties their toolchain to Mathlib's monthly cadence. lexcore's semantics (three-valued conditions, integer and enum comparisons, rule verdicts) need nothing beyond core Lean. The two largest Lean law projects (lean-us-law, lean-cn-law) are core-only too. Batteries is used only from a **nested tooling package**, for `runLinter`. Anything that needs real analysis goes in a separate package. Details in [dependencies-linters.md](dependencies-linters.md).
2. **Reservoir: eligible with no manual step.** The root `lake-manifest.json`, the full `lakefile.toml` metadata and the Apache-2.0 `LICENSE` with a per-source `NOTICE` are in place. Releases are semver `v0.x.y` tags, the only `v*` tags, with a minor bump on every toolchain change. Details in [lake-reservoir.md](lake-reservoir.md).
3. **doc-gen4 in a nested `docbuild/`, pinned to the toolchain**, with docstrings required on every provision and observation, built in CI and published to GitHub Pages. **Verso** carries the type-checked narrative guide, and **Verso Blueprint** carries the per-jurisdiction formalisation plan. Both are nested packages, so they never reach downstream manifests.
4. **Stable Lean only, bumped within 7 days, by `lean-update`.** Lean 4.37.0 has been out since 14 Dec 2026, so the first bump is due now.
5. **Agents: lookup through our own MCP server, proofs through lean-lsp-mcp now and Lean Beam later.** We do not build our own Lean interaction layer.

## Already done

- `lakefile.toml` carries `version`, `description`, `keywords`, `homepage`, `license` and `licenseFiles`, checked with `lake reservoir-config`.
- The root `lake-manifest.json` is committed.
- The Apache-2.0 `LICENSE` and the per-source `NOTICE` and `corpus/MANIFEST.json` are in the shape Reservoir needs.
- CI pins elan with a checksum, greps for `sorry` and `native_decide`, audits axioms with `scripts/AuditAxioms.lean`, and re-pins provenance.
- `AGENTS.md` documents the CLI and the hard rules for agents.
- An [identifier crosswalk](lean-us-law-crosswalk.md) with lean-us-law reports the shared
  17 CFR section ids, lean-us-law statuses and subdivision paths, and their divergences.
  It marks source hashes as unavailable from lean-us-law.
- The [eCFR hash follow-up](lean-us-law-hashes.md) verifies all 938 pinned identifiers
  against official versioner XML: all reproduce at lexcore's `as_of` dates, 937 match the
  2026-12-03 edition, and 40.11's section root differs at that earlier edition (#78).

## Now

| Item | Issue | Effort | Depends on |
|---|---|---|---|
| Record the core-only dependency policy as an ADR; CI rejects a runtime `require` | [#58](https://github.com/esploro-group/lexcore/issues/58) | S | none |
| Bump to Lean v4.37.0; CI reads the toolchain from `lean-toolchain` | [#12](https://github.com/esploro-group/lexcore/issues/12) | S | none |
| Automate toolchain bumps with `lean-update` | [#66](https://github.com/esploro-group/lexcore/issues/66) | S | #12 |
| Independent kernel replay (leanchecker, nanoda) and `--wfail` in CI | [#61](https://github.com/esploro-group/lexcore/issues/61) | S | none |
| Reservoir eligibility check in CI | [#71](https://github.com/esploro-group/lexcore/issues/71) | S | #61 |
| Check every module is imported from the root and every corpus file has its header | [#62](https://github.com/esploro-group/lexcore/issues/62) | S | none |
| Check that the Lake and Python package versions match | [#55](https://github.com/esploro-group/lexcore/issues/55) | S | none |
| README toolchain compatibility table | [#56](https://github.com/esploro-group/lexcore/issues/56) | S | none |
| CHANGELOG and a written versioning policy | [#67](https://github.com/esploro-group/lexcore/issues/67) | S | none |
| Nested `lint/` package with Batteries `runLinter`; core `linter.missingDocs` | [#63](https://github.com/esploro-group/lexcore/issues/63) | S | none |
| Split `Lexcore` and `LexcoreCorpus` libraries | [#59](https://github.com/esploro-group/lexcore/issues/59) | S | none |
| Adopt the module system in the core and the generated corpus | [#60](https://github.com/esploro-group/lexcore/issues/60) | M | #59 |
| Generator emits docstrings (citation, URL, version date, hash) for every corpus declaration | [#64](https://github.com/esploro-group/lexcore/issues/64) | M | none |
| doc-gen4 API docs in a nested `docbuild/`, built in CI and published to GitHub Pages | [#65](https://github.com/esploro-group/lexcore/issues/65) | S | none |
| `llms.txt` and a lean-lsp-mcp section in `AGENTS.md` | [#69](https://github.com/esploro-group/lexcore/issues/69) | S | none |
| `lexcore mcp`: lookup-only MCP server over `show`, `list`, `observations` and `guide --json` | [#70](https://github.com/esploro-group/lexcore/issues/70) | M | none |
| Akoma Ntoso identifiers on `Provision`; UK text from legislation.gov.uk `/data.akn` | [#68](https://github.com/esploro-group/lexcore/issues/68) | M | none |
| Self-hosted Loogle over `Lexcore`, tried by maintainers and agents | none yet | S | none |

## Next

| Item | Issue | Effort | Depends on |
|---|---|---|---|
| Verso guide v0: Reading lexcore, UK chapter, Building on lexcore, Interop | [#72](https://github.com/esploro-group/lexcore/issues/72) | M | #65 |
| Verso Blueprint pilot for the UK (FSMA s21 and its cross-references) | [#73](https://github.com/esploro-group/lexcore/issues/73) | M | #64, #72 |
| Verdict evaluation in the Python package through LeanInteract (compiled Lean is the source of truth) | [#74](https://github.com/esploro-group/lexcore/issues/74) | M | #70 |
| Benchmark v0 (UK): autoformalisation, scenario verdicts, consistency proofs, with a held-out split | [#75](https://github.com/esploro-group/lexcore/issues/75) | M | #74 |
| Replace the vendored copy in carveout with a pinned dependency, after the first release | [#11](https://github.com/esploro-group/lexcore/issues/11) | S | a tagged release |

## Later

| Item | Issue | Effort | Depends on |
|---|---|---|---|
| Blueprints for every G20 jurisdiction in the register, plus a summary page | [#76](https://github.com/esploro-group/lexcore/issues/76) | L | #73 |
| Exports: stable JSON schema, AKN references, OpenFisca parameter YAML, then experimental Catala scopes | [#77](https://github.com/esploro-group/lexcore/issues/77) | M–L | #68 |
| Differential tests against Catala and OpenFisca encodings | [#79](https://github.com/esploro-group/lexcore/issues/79) | M | #77 |
| Cross-reference eCFR Title 17 provisions with lean-us-law | [#78](https://github.com/esploro-group/lexcore/issues/78) | M | #68 |
| A shared provision identity and hash convention with other Lean law projects (see [legal-interop.md](legal-interop.md)) | none yet | M | #68 |
| Lean Beam integration once it ships with Lean; Nerodia binding prototype | [#80](https://github.com/esploro-group/lexcore/issues/80) | M | FRO releases |
| Weekly non-blocking CI job against the latest Lean release candidate | [#81](https://github.com/esploro-group/lexcore/issues/81) | S | #12 |
| Benchmark across jurisdictions, and a LeanDojo-v2/Pantograph tracing dataset | none yet | L | #75 |
| Adopt `lake check --paranoid` and the Lean formatter when they ship | none yet | S | FRO releases |
| If needed, a separate `lexcore-analysis` package (Mathlib-based) for quantitative proofs | none yet | L | demand |

Effort: S is under a day, M is a few days, L is a week or more.
