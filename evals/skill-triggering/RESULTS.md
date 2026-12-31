# Skill-triggering eval — results

Run of `scripts/eval_skill_triggering.py` with the plugin loaded from this checkout: Claude Code
CLI **2.1.351**, 20 skills available (17 Claude Code built-in + the plugin's three),
`--max-turns 3`, `--allowedTools "Skill,mcp__plugin_lexcore_lexcore__*"`, `--setting-sources ""`,
one run per prompt, no timeouts. Runs of 2026-12-31 (UTC).

## The model

The numbers in the tables are from **`DEEP`** — a combination model id on a local
Anthropic-compatible model gateway (`owned_by: combo`). It is **not a Claude model**, and the
gateway does not say which models it routes to.

A Claude model could not be run from here. Of the Anthropic model ids the gateway lists, only
`openrouter/anthropic/claude-haiku-5.5` is reachable (the others return `402`, credits), and on
claude-haiku-5.5 the eval does not work: in a full serial run it called `Skill` on **none** of the
40 prompts (0/10 on each skill, 10/10 on the negatives) and answered with the MCP tools directly
or from its own knowledge. So these are `DEEP` numbers, not Claude numbers: a Claude run on a
stronger model still has to be done before the numbers are cited.

## Summary — current skills (`DEEP`)

| expected | prompts | right skill | other skill | no skill |
|---|---|---|---|---|
| `lexcore:lexcore-cite` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-check-coverage` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-formalise` | 10 | 10 | 0 | 0 |
| `none` | 10 | 10 | 0 | 0 |

The bar from #82 — each skill on at least 8 of its 10 prompts and on none of the negatives — is
met on this model. Raw per-prompt records: [`results.jsonl`](results.jsonl).

## What was tuned

`skills/lexcore-formalise/SKILL.md` — the `description` frontmatter only. Before:

> Write or extend a lexcore Lean 4 formalisation of a pinned provision, following
> FORMALISATION.md - citations pinned by hash, an observation for every interpretive choice,
> fail-closed proofs. Use when contributing to the lexcore repository and asked to formalise a
> section, article or rule, add an exception or observation, or fix a formalisation.

After:

> Formalise a financial-regulation provision in Lexcore's Lean 4 library (Lexcore/<JUR>/...): pin
> citations by sha256, write an observation for every interpretive choice, prove fail-closed
> theorems, add worked examples. Use when asked to formalise a section, article or rule (FSMA,
> MiCA, Rule 144, Bank Act, CFR), add or fix a lexcore formalisation or Lean module, add an
> observation, exception or worked example.

The change drops the "contributing to the lexcore repository" condition, names the regimes a
request is likely to mention, and lists "worked example" among the triggers.

## Before and after — all three skills (`DEEP`)

Same script, same settings; only the description differs. Before:
[`results-before.jsonl`](results-before.jsonl).

| expected | before: right skill | after: right skill | before: no skill | after: no skill |
|---|---|---|---|---|
| `lexcore:lexcore-cite` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-check-coverage` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-formalise` | 8 | 10 | 2 | 0 |
| `none` (no skill is right) | 10 | 10 | — | — |

Before, `formalise-07` ("add a worked example that escalates when a fact is unknown") and
`formalise-09` ("add the observations for the new provision I just pinned") were answered without
loading the skill — the agent ran shell commands instead. After, every prompt loads the expected
skill, and no negative prompt loads one. The other two skills' counts are unchanged.

The misses move between runs: an earlier run of the same "before" description (2026-12-30, same
settings) missed `formalise-06` and `formalise-07` instead of 07 and 09. One run per prompt is
sampling.

## Notes

* `--allowedTools "Skill,mcp__plugin_lexcore_lexcore__*"`: the only tools a run allows are the
  ones this eval observes (the two `Skill`/MCP calls it records); shell, file writes and the web
  stay on the CLI's default permission behaviour and are not granted. These runs were made with
  that flag; the first run of 2026-12-30 used `--dangerously-skip-permissions` and was rerun.
* `--max-turns 3`: an agent may look around before it reaches for a skill. With `--max-turns 1`
  (not committed) `lexcore-formalise` scored 7/10.
* One run per prompt: a single miss or hit is sampling, not a rate estimate. The before/after
  difference is a description that names the requests' language, not a measured effect size.
* The run happens in an empty temporary directory, not in a lexcore checkout; see the
  [README](README.md) for what that means for `lexcore-formalise`.
