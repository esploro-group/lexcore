# Contributing to lexcore

Thank you for helping. We welcome four kinds of contribution, and value the first two most:

- **Corrections** to a formalisation or an observation, citing the provision text.
- **New formalisations** of provisions already in the corpus. Follow
  [FORMALISATION.md](FORMALISATION.md).
- **New corpus documents** from primary sources, especially from G20 economies not yet covered.
- **Tooling**: connectors, checks and documentation.

## Finding and claiming work

- Open work is on the [Esploro roadmap board](https://github.com/orgs/esploro-group/projects/1).
  Issues labelled `good first issue` are small and say what "done" means. `register` issues are
  source research (licences, official URLs) and need no Lean.
- To claim an issue, comment on it. If there has been no activity for two weeks, someone else may
  pick it up.
- Questions are welcome in the [Esploro Discussions](https://github.com/orgs/esploro-group/discussions).

## Setup

You need [uv](https://docs.astral.sh/uv/) and, for the Lean side,
[elan](https://github.com/leanprover/elan). The toolchain is pinned in `lean-toolchain`. There is
no mathlib, so the first `lake build` takes about a minute.

```sh
uv sync --all-extras
uv run lexcore verify
lake build
```

## Checks (all must pass; CI runs them)

```sh
uv run ruff check . && uv run ruff format --check .
uv run pytest
uv run lexcore verify                 # corpus hashes and manifest
uv run lexcore gen-lean --check       # Lexcore/Corpus/ matches the manifest
uv run lexcore check-imports          # every module imported from Lexcore.lean; corpus headers
lake build
lake env lean scripts/AuditAxioms.lean
(cd lint && lake lint)                # Batteries environment linters (nested package)
uv run lexcore registry --export      # then commit index/registry.json if it changed
```

`lakefile.toml`, `pyproject.toml`, `src/lexcore/__init__.py` and `.claude-plugin/plugin.json`
must carry the same version (`tests/test_versions.py` checks it).

The README images in `docs/assets/readme/` are generated: after a corpus or registry change, run
`uv run python scripts/readme_assets.py` and commit the result. The session card is rendered from
a recorded real run (`docs/assets/readme/session.json`); replace that file only with another real
run.

## Adding or updating a corpus document

1. Ingest it from the primary source:
   `uv run python -m lexcore.ingest <source> <doc> [--as-of YYYY-MM-DD]`. This writes
   `corpus/<source>/<doc>.jsonl` and rebuilds `corpus/MANIFEST.json`.
2. Check that the licence allows redistribution. If it does not, the connector must set
   `store_text: false`. The text is then withheld and only the hashes are committed.
3. Run `uv run lexcore gen-lean` and commit the generated Lean with the corpus change.
4. If any provision a formalisation cites has changed, `lake build` fails. Update those
   formalisations and their observations in the same pull request, and say in the description
   what changed in the law.

Never edit a corpus file by hand, and never write a hash yourself.

A new source (a new country's legislation site) needs a connector in `src/lexcore/ingest/sources/`
that respects the site's robots.txt and terms, segments documents into provisions with stable ids,
and records the licence and attribution. Open an issue first to agree the id scheme.

## Versions, tags and the changelog

- Versions are semver. Before 1.0, a change to `lean-toolchain` or to the corpus (new or amended
  provisions, new hashes) is a **minor** bump; a fix to an observation's text, or any other fix,
  is a **patch**. Record every change under "Unreleased" in [CHANGELOG.md](CHANGELOG.md).
- Release tags are `v0.x.y` and equal `"v" + version`; they are lexcore's only `v*` tags
  (Reservoir reads `v*` tags as releases). Maintainers create them; never push a tag in a pull
  request.

## Bumping the Lean toolchain

One pull request, within a week of a stable Lean release (stable only, never an `-rc`):

1. `lean-toolchain`: the new `leanprover/lean4:vX.Y.Z` (patch releases too). CI reads the toolchain
   from this file; copy it to `docbuild/lean-toolchain` (CI checks they agree).
2. `docbuild/lakefile.toml`: doc-gen4 `rev` to the same tag, then `cd docbuild && lake update
   doc-gen4` (CI checks they agree). doc-gen4 sometimes tags a release hours after Lean does;
   wait for the tag. The same for any other nested package (Verso, Batteries)
   once there is one.
3. The toolchain table in README.md ("Use it from a Lean project").
4. A minor version bump in all four version files, and a CHANGELOG entry.
5. `lake build`, the axiom audit and `uv run lexcore registry --export` must pass with no change
   to `index/registry.json` beyond what the release notes explain.

## Pull requests

- Keep them small: one document, or one formalisation, per pull request.
- Explain in the description which observations you added or changed, and why.
- Do not mark anything as legally reviewed unless it has been reviewed, and say by whom.
- Commit messages: an imperative subject, and a short body that says why.

## Credit, and getting hired

- Every merged pull request puts you on this project's contributor wall and the [org wall](https://github.com/esploro-group), and you are credited by GitHub handle in the release notes.
- An [`integration` issue](https://github.com/search?q=org%3Aesploro-group+is%3Aissue+is%3Aopen+label%3Aintegration&type=issues) credits you on the walls of both projects it connects, and a no-code [`listing` issue](https://github.com/search?q=org%3Aesploro-group+is%3Aissue+is%3Aopen+label%3Alisting&type=issues) credits you once the list merges your entry. See [ways to contribute](https://github.com/esploro-group/.github/blob/main/notes/contributing-paths.md).
- Once you have a merged contribution, a complete GitHub profile and your own profile picture, add yourself to **[Esploro talent](https://github.com/esploro-group/talent)**, the hub where organisations find people for the new era of financial work. Your page links your merged pull requests as proof of work.

Contributions stay volunteer. Esploro doesn't broker work or take fees; organisations contact you directly.

## Licence

By contributing, you agree that your code contributions are licensed under Apache-2.0. Corpus
texts keep their source licences. See [NOTICE](NOTICE).

No CLA or DCO sign-off is needed.

## Conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md). Report security issues as
described in [SECURITY.md](SECURITY.md), not in public issues.
