# CI (lean-action) and keeping up with Lean releases

_Checked 2026-12-29._

## Where Lean is now

- Lean ships a stable release **every month**, usually mid-month, and it is typically identical to the last release candidate. The next `-rc1` follows straight away ([tags and branches](https://leanprover-community.github.io/contribute/tags_and_branches.html)).
- **v4.37.0 became stable on 14 Dec 2026**. v4.36.0 came out on 16 Nov 2026, and v4.37.0-rc1 on 18 Nov ([lean4 releases](https://github.com/leanprover/lean4/releases)). lexcore moved to **v4.37.0** in [#12](https://github.com/esploro-group/lexcore/issues/12) and to the **v4.37.1** patch release in [#93](https://github.com/esploro-group/lexcore/issues/93).
- Per-version release notes: `https://lean-lang.org/doc/reference/latest/releases/v4.XX.0/` ([index](https://lean-lang.org/doc/reference/latest/releases/)).

## Current CI

`.github/workflows/ci.yml` already installs a **pinned elan with a checksum**, checks that `lean-toolchain` equals a hard-coded `LEAN_TOOLCHAIN`, greps for `sorry`/`admit`/`native_decide`/`axiom`, runs `scripts/AuditAxioms.lean`, and tests provenance by re-pinning s21(3) and expecting the build to fail. `drift.yml` runs a weekly source-drift check. This is stricter than lean-action's defaults, so keep it. A separate `kernel-replay` job adds independent checks, described below. CI reads the toolchain from `lean-toolchain`, so a bump touches only that file (and the nested-package revs).

## Independent kernel replay

The `kernel-replay` job in `.github/workflows/ci.yml` runs pinned `leanprover/lean-action@v1` with a build under `--wfail`, the axiom audit rooted at `Lexcore`, `leanchecker`, and `nanoda` with `sorry` disallowed. Its axiom allow-list matches `scripts/AuditAxioms.lean`: `propext`, `Classical.choice`, and `Quot.sound`. It has only `contents: read` and uses no secrets or runner-level namespace changes.

`nanoda` is deliberately retained for the current v4.37.x pin. `lean-action@v1` marks it deprecated from Lean v4.38.0-rc1 onward, where it only emits a warning and checks nothing. A following step therefore fails the job unless `nanoda-status` is exactly `SUCCESS`, so a toolchain bump cannot silently turn the replay into a no-op. Moving to `lake-check: paranoid`, which needs a runner that permits unprivileged user namespaces, is a separate decision at that upgrade.

## Weekly release-candidate canary

`.github/workflows/lean-rc.yml` runs every Monday at 07:17 UTC and can also be dispatched manually. It reads the `leanprover/lean4` release list, selects the newest prerelease matching `vX.Y.Z-rcN` whose `X.Y.Z` is newer than the stable tag in `lean-toolchain`, and runs the same Lean build, axiom audit, registry freshness and provenance checks as `ci.yml` after overwriting only the runner's `lean-toolchain`. If no newer RC exists, the job reports a notice and skips successfully. The workflow has only `schedule` and `workflow_dispatch` triggers, `contents: read`, and no auto-PR, issue or push behavior, so an RC failure is visible in the Actions tab without blocking `main` or changing the stable pin. The automatic read-only `github.token` is exposed only to the release-list step.

## lean-action

`leanprover/lean-action@v1` is the standard CI action ([repo](https://github.com/leanprover/lean-action)). The inputs relevant to lexcore:

| Input | Use in lexcore |
|---|---|
| `build`, `build-args: "--wfail"` | Fail the build on warnings |
| `test` | `lake test` (a Lean test driver for verdict regression tests) |
| `lint` | `lake lint`. See [dependencies and linters](dependencies-linters.md) for running it from the nested tooling package via `lake-package-directory` |
| `axiom-audit`, `axiom-audit-allow`, `axiom-audit-root: Lexcore` | Overlaps with `scripts/AuditAxioms.lean`. Optional second opinion |
| `leanchecker`, `nanoda`, `nanoda-allow-sorry: false` | Independent kernel replay |
| `check-reservoir-eligibility` | Turn on, advisory only: the step runs with `continue-on-error: true` because the 2-star criterion is outside the repo ([#71](https://github.com/esploro-group/lexcore/issues/71)) |
| `use-mathlib-cache: false` | No Mathlib |
| `use-github-cache` | Default on |

`mk_all-check` needs Batteries' `mk_all`. Use the Python CLI's import check instead, or run it from the tooling package.

Sketch:

```yaml
name: lean
on: [push, pull_request]
jobs:
  lean:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: leanprover/lean-action@v1
        with:
          build-args: "--wfail"
          axiom-audit: true
          axiom-audit-allow: "propext,Quot.sound"
          axiom-audit-root: "Lexcore"
          leanchecker: true
          nanoda: true
          nanoda-allow-sorry: false
          use-mathlib-cache: false
      - run: uv run lexcore check-imports && uv run lexcore check-hashes   # proposed Python CLI checks (#62)
  docs:
    # build docbuild/ on pull requests, deploy to Pages on main (#65)
```

Pin lean-action to a major version (`@v1`) and let Dependabot's `github-actions` ecosystem bump it. Other projects already get lean-action bumps this way ([example](https://github.com/i2y/connect-lean/pull/2)).

## Automatic toolchain bumps

Dependabot has no Lean ecosystem ([wvlet/uni PR #1055](https://github.com/wvlet/uni/pull/1055)). The options:

1. **`leanprover-community/lean-update`** (recommended). It runs on a schedule, does `lake update` with the latest Lean, builds, and on success opens a PR. With `update_if_modified: lean-toolchain` it does nothing unless the toolchain actually changed, and its `result` output can drive a failure notification ([repo](https://github.com/leanprover-community/lean-update)). It needs `contents`, `pull-requests` and `issues` write permissions, plus the repo setting that lets Actions create PRs.
2. A small custom workflow that reads the "Latest" lean4 release, skips `-rc`, writes `lean-toolchain` and opens a PR through a **GitHub App token**. PRs opened with the default `GITHUB_TOKEN` do not trigger other workflows, so CI would not run on them ([wvlet/uni PR #1055](https://github.com/wvlet/uni/pull/1055)).
3. Open an issue instead of a PR, as seLe4n does ([issue #1217](https://github.com/swva-technologies/seLe4n/issues/1217)). This is too passive for a library.

**Policy for lexcore**
- **Stable releases only on `main`.** Consumers in compliance settings want stable toolchains.
- An optional, CI-only `rc` job ([`.github/workflows/lean-rc.yml`](../../.github/workflows/lean-rc.yml)) tries the latest `-rcN` each week and posts a non-blocking status. Breakage then shows up about four weeks early. (Mathlib's equivalent is `bump/v4.X.0` branches, which is too heavy here.)
- **Bump in one PR:** `lean-toolchain`, `docbuild/` doc-gen4 `rev`, the `blueprint/` and `site/` Verso revs, the tooling-package Batteries rev, the Python package's pinned toolchain, and the README compatibility table. Cut a minor release, as described in [Lake and Reservoir](lake-reservoir.md).
- Target: on the new stable within **7 days** of its release.
- Implemented as option 2 in `.github/workflows/lean-bump.yml` (stable only: lean-update would also propose `-rc` releases). It opens a pull request through a GitHub App token once `LEAN_BUMP_APP_CLIENT_ID` and `LEAN_BUMP_APP_KEY` are configured, and an issue until then.
- Tracked in [#12](https://github.com/esploro-group/lexcore/issues/12) (CI reads `lean-toolchain`), [#66](https://github.com/esploro-group/lexcore/issues/66) (lean-update) and [#81](https://github.com/esploro-group/lexcore/issues/81) (weekly `rc` job).

## Being a downstream canary (later)

The FRO's Y4-1 roadmap plans to "expand downstream regression testing for core libraries and Lean projects" ([roadmap](https://lean-lang.org/fro/roadmap/y4-1/)). Lean core changes are already tested against Batteries and Mathlib in `leanprover/downstream-lean4` ([example PR](https://github.com/leanprover/downstream-lean4/pull/111)). lexcore is core-only, builds quickly and is non-mathematical, so it makes a cheap and distinctive regression target once its releases are stable.
