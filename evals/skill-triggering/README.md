# Skill-triggering eval

Does the lexcore plugin load the right skill for the right request — and no skill for anything
else?

`prompts.jsonl` has 40 prompts: 10 for each of the three skills (`lexcore-cite`,
`lexcore-check-coverage`, `lexcore-formalise`) and 10 that should trigger none. For each prompt
`scripts/eval_skill_triggering.py` runs Claude Code headless with the plugin loaded and records
the `Skill` tool call the agent made. `results.jsonl` is the raw per-prompt record and
`RESULTS.md` the summary table derived from it.

## Running it locally

It needs an authenticated Claude Code CLI (`claude`), so it is not a CI job.

```bash
export ANTHROPIC_API_KEY=...              # or ANTHROPIC_AUTH_TOKEN for a gateway
export LEXCORE_BIN="$PWD/.venv/Scripts/lexcore.exe"   # or put `lexcore` on PATH, for the MCP server

python3 scripts/eval_skill_triggering.py \
  --out evals/skill-triggering/results.jsonl \
  --summary evals/skill-triggering/RESULTS.md
```

Useful options: `--only cite-01,formalise-` for a subset, `--jobs 4` to run prompts at once,
`--model NAME` to pin the model, `--timeout 180` seconds per prompt, `--plugin-dir DIR` to point
at another checkout.

The script exits `0` when each skill triggers on at least 8 of its 10 prompts and on none of the
negatives, `1` otherwise — the bar from the issue.

## What a run is

For every prompt, in a fresh empty temporary directory:

```bash
claude -p --plugin-dir <repo> --output-format stream-json --verbose --max-turns 3 \
  --allowedTools "Skill,mcp__plugin_lexcore_lexcore__*" --setting-sources "" <prompt>
```

* `--allowedTools` grants only `Skill` and the plugin's MCP tools — the two things the eval
  observes. Shell, file writes and the web stay on the CLI's default permission behaviour and
  are not granted; the script never passes `--dangerously-skip-permissions`.
* `--setting-sources ""` leaves the user's own settings and other installed plugins out, so the
  skills in play are the plugin's three plus Claude Code's built-in ones.
* `--max-turns 3` lets the agent look around before it reaches for a skill, and stops it before
  it settles in to the answer.
* The plugin's `.mcp.json` starts `lexcore mcp`; that needs `lexcore` on `PATH` or `LEXCORE_BIN`.

Each result line in `results.jsonl` records: `id`, `expected`, `prompt`, the first skill chosen
(`skill`) and all skills in `skills`, the `tool_names` called, any `mcp_tools`, `timed_out`,
`exit_code`, `result_subtype`, `duration_ms`, and the run's `model`, `claude_code_version`,
`session_id` and `skills_available`.

## Reading the table

`RESULTS.md` counts, per expected bucket, how often the right skill fired, another skill fired,
or no skill fired. A miss is a prompt the agent answered without the skill; for the negative
bucket a "right" result is no skill at all.

## Limitations

* One model and one CLI version per run; the committed results note both. Prompts are run once —
  a single miss or hit is sampling, not a rate estimate. What triggers a skill depends on the
  model: the committed run is on a Claude model; earlier runs on a local combo model are not
  comparable.
* Three turns at most: the eval measures what the agent reaches for, not how well the skill then
  works.
* The working directory is an empty temp directory, not a lexcore checkout. Prompts that only
  make sense inside a checkout ("fix the Rule 144 formalisation ...") can misfire there; the
  skills that read the corpus over MCP do not depend on it.
* The negative prompts are ordinary questions from other domains; they are not adversarial.
