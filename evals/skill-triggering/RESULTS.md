# Skill-triggering eval — results

Run of `scripts/eval_skill_triggering.py` on 2026-12-30 (UTC) with the plugin loaded from this
checkout: Claude Code CLI **2.1.351**, model **`DEEP`** (a local Anthropic-compatible gateway),
20 skills available (17 Claude Code built-in + the plugin's three), `--max-turns 3`, one run per
prompt, no timeouts (median 56 s per prompt).

## Summary — current skills

| expected | prompts | right skill | other skill | no skill |
|---|---|---|---|---|
| `lexcore:lexcore-cite` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-check-coverage` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-formalise` | 10 | 10 | 0 | 0 |
| `none` | 10 | 10 | 0 | 0 |

The bar from #82 — each skill on at least 8 of its 10 prompts and on none of the negatives — is
met, and no negative prompt loaded a skill.

Raw per-prompt records: [`results.jsonl`](results.jsonl).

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

## Before and after — all three skills

Same script, same settings; only the description differs. Before:
[`results-before.jsonl`](results-before.jsonl).

| expected | before: right skill | after: right skill | before: no skill | after: no skill |
|---|---|---|---|---|
| `lexcore:lexcore-cite` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-check-coverage` | 10 | 10 | 0 | 0 |
| `lexcore:lexcore-formalise` | 8 | 10 | 2 | 0 |
| `none` (no skill is right) | 10 | 10 | — | — |

Before, `formalise-06` ("fix the Rule 144 formalisation so it handles the affiliate exception")
and `formalise-07` ("add a worked example that escalates when a fact is unknown") were answered
without loading the skill — the agent ran shell commands instead. After, both load
`lexcore-formalise`. The other two skills' counts are unchanged, and no negative prompt loaded a
skill in either run.

## Notes

* One run per prompt: a single miss or hit is sampling, not a rate. The before/after difference
  here is a description that names the requests' language, not a measured effect size.
* `--max-turns 3`: an agent may look around before it reaches for a skill. With `--max-turns 1`
  (not committed) `lexcore-formalise` scored 7/10 — the same two prompts were cut off while it
  was still exploring.
* The run happens in an empty temporary directory, not in a lexcore checkout; see the
  [README](README.md) for what that means for `lexcore-formalise`.
