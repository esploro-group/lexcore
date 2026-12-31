#!/usr/bin/env python3
"""Run the skill-triggering eval for the lexcore Claude Code plugin.

    python3 scripts/eval_skill_triggering.py --out evals/skill-triggering/results.jsonl

For every prompt in `evals/skill-triggering/prompts.jsonl` this runs Claude Code headless with the
plugin loaded from the checkout, in an empty temporary directory:

    claude -p --plugin-dir <repo> --output-format stream-json --verbose --max-turns 3 \
      --allowedTools Skill,mcp__plugin_lexcore_lexcore__* <prompt>

and records which plugin skill the agent reached for (a `Skill` tool call) and which MCP tools it
called (`mcp__plugin_lexcore_lexcore__*`). `--max-turns 3` lets the agent look around before it
reaches for a skill and stops it before it settles in to the answer. The only tools the run
allows are `Skill` and the plugin's MCP tools — the ones this eval observes; shell, file writes
and the web stay on the CLI's default permission behaviour and are not granted.

The run passes `--setting-sources ""` by default, so skills from other installed plugins and the
user's own settings are not in play; export `ANTHROPIC_API_KEY` (or `ANTHROPIC_AUTH_TOKEN` for a
gateway) so the CLI can authenticate without the user settings. The plugin's MCP server is started
from `.mcp.json`; it needs the `lexcore` command on `PATH` or `LEXCORE_BIN` set.

Needs an authenticated `claude` CLI (Claude Code), so this is not a CI job.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROMPTS = ROOT / "evals/skill-triggering/prompts.jsonl"
ALLOWED_TOOLS = "Skill,mcp__plugin_lexcore_lexcore__*"
BUCKETS = [
    "lexcore:lexcore-cite",
    "lexcore:lexcore-check-coverage",
    "lexcore:lexcore-formalise",
    "none",
]


def load_prompts(path: Path) -> list[dict]:
    prompts = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            prompts.append(json.loads(line))
    return prompts


def read_events(text: str) -> list[dict]:
    """The stream-json events in `text`. Lines the CLI prints outside the stream are ignored."""
    events = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    return events


def summarize_stream(events: list[dict]) -> dict:
    """What one run did: skills reached for, tool calls, model and CLI version."""
    out = {
        "skills": [],
        "tool_names": [],
        "mcp_tools": [],
        "model": None,
        "claude_code_version": None,
        "session_id": None,
        "skills_available": None,
        "result_subtype": None,
    }
    for ev in events:
        kind = ev.get("type")
        if kind == "system" and ev.get("subtype") == "init":
            out["model"] = ev.get("model")
            out["claude_code_version"] = ev.get("claude_code_version")
            out["session_id"] = ev.get("session_id")
            out["skills_available"] = len(ev.get("skills") or [])
        elif kind == "assistant":
            for block in (ev.get("message") or {}).get("content") or []:
                if block.get("type") != "tool_use":
                    continue
                name = block.get("name") or ""
                out["tool_names"].append(name)
                if name == "Skill":
                    skill = (block.get("input") or {}).get("skill")
                    if skill and skill not in out["skills"]:
                        out["skills"].append(skill)
                if name.startswith("mcp__") and name not in out["mcp_tools"]:
                    out["mcp_tools"].append(name)
        elif kind == "result":
            out["result_subtype"] = ev.get("subtype")
    return out


def build_command(args, prompt: str) -> list[str]:
    cmd = [
        args.claude,
        "-p",
        "--plugin-dir",
        str(args.plugin_dir),
        "--output-format",
        "stream-json",
        "--verbose",
        "--max-turns",
        str(args.max_turns),
        "--allowedTools",
        ALLOWED_TOOLS,
    ]
    if args.setting_sources is not None:
        cmd += ["--setting-sources", args.setting_sources]
    if args.model:
        cmd += ["--model", args.model]
    cmd.append(prompt)
    return cmd


def run_prompt(item: dict, args) -> dict:
    started = time.monotonic()
    timed_out = False
    cwd = tempfile.mkdtemp(prefix="lexcore-skill-eval-")
    try:
        try:
            proc = subprocess.run(
                build_command(args, item["prompt"]),
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=args.timeout,
            )
            stdout, exit_code = proc.stdout, proc.returncode
        except subprocess.TimeoutExpired as e:
            timed_out = True
            exit_code = None
            stdout = (
                e.stdout
                if isinstance(e.stdout, str)
                else (e.stdout or b"").decode("utf-8", "replace")
            )
    finally:
        shutil.rmtree(cwd, ignore_errors=True)
    summary = summarize_stream(read_events(stdout))
    return {
        "id": item["id"],
        "expected": item["expected"],
        "prompt": item["prompt"],
        "skill": summary["skills"][0] if summary["skills"] else None,
        "skills": summary["skills"],
        "tool_names": summary["tool_names"],
        "mcp_tools": summary["mcp_tools"],
        "timed_out": timed_out,
        "exit_code": exit_code,
        "result_subtype": summary["result_subtype"],
        "duration_ms": int((time.monotonic() - started) * 1000),
        "model": summary["model"],
        "claude_code_version": summary["claude_code_version"],
        "session_id": summary["session_id"],
        "skills_available": summary["skills_available"],
    }


def markdown_summary(records: list[dict]) -> str:
    """The results table: per expected bucket, how often the right skill fired."""
    lines = [
        "| expected | prompts | right skill | other skill | no skill |",
        "|---|---|---|---|---|",
    ]
    for bucket in BUCKETS:
        got = [r for r in records if r["expected"] == bucket]
        if not got:
            continue
        if bucket == "none":
            right = sum(1 for r in got if not r["skill"])
            other = sum(1 for r in got if r["skill"])
            none = 0
        else:
            right = sum(1 for r in got if r["skill"] == bucket)
            other = sum(1 for r in got if r["skill"] and r["skill"] != bucket)
            none = sum(1 for r in got if not r["skill"])
        lines.append(f"| `{bucket}` | {len(got)} | {right} | {other} | {none} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prompts", type=Path, default=DEFAULT_PROMPTS, help="prompt set (JSON Lines)")
    ap.add_argument(
        "--out", type=Path, help="where to write the raw per-prompt results (JSON Lines)"
    )
    ap.add_argument("--summary", type=Path, help="write the markdown results table here")
    ap.add_argument("--model", help="model for the run (passed to --model)")
    ap.add_argument("--claude", default="claude", help="the Claude Code CLI (default: claude)")
    ap.add_argument(
        "--plugin-dir", type=Path, default=ROOT, help="plugin checkout (default: this repo)"
    )
    ap.add_argument("--timeout", type=int, default=240, help="seconds per prompt (default: 240)")
    ap.add_argument("--max-turns", type=int, default=3, help="model turns per prompt (default: 3)")
    ap.add_argument("--jobs", type=int, default=1, help="prompts to run at once (default: 1)")
    ap.add_argument("--only", help="comma-separated prompt ids or id prefixes to run")
    ap.add_argument(
        "--setting-sources",
        default="",
        help='passed to --setting-sources; "" (default) means the plugin\'s skills only',
    )
    args = ap.parse_args(argv)

    prompts = load_prompts(args.prompts)
    if args.only:
        wanted = [s.strip() for s in args.only.split(",") if s.strip()]
        prompts = [p for p in prompts if any(p["id"].startswith(w) for w in wanted)]
    if not prompts:
        print("no prompts to run", file=sys.stderr)
        return 2

    records: list[dict] = []
    if args.jobs > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for rec in pool.map(lambda p: run_prompt(p, args), prompts):
                records.append(rec)
                print(f"{rec['id']}: {rec['skill'] or 'no skill'} ({rec['duration_ms']} ms)")
        records.sort(key=lambda r: [p["id"] for p in prompts].index(r["id"]))
    else:
        for item in prompts:
            rec = run_prompt(item, args)
            records.append(rec)
            print(f"{rec['id']}: {rec['skill'] or 'no skill'} ({rec['duration_ms']} ms)")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="\n") as f:
            for rec in records:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"wrote {args.out}")

    table = markdown_summary(records)
    print()
    print(table)
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(table, encoding="utf-8")
        print(f"wrote {args.summary}")

    # the bar from the issue: each skill on >= 8 of its 10 prompts, and on none of the negatives
    ok = True
    for bucket in BUCKETS[:-1]:
        got = [r for r in records if r["expected"] == bucket]
        hits = sum(1 for r in got if r["skill"] == bucket)
        if len(got) >= 10 and hits < 8:
            ok = False
            print(f"MISS: {bucket} hit {hits}/{len(got)} (needs 8 of 10)", file=sys.stderr)
    none_hits = [r for r in records if r["expected"] == "none" and r["skill"]]
    if none_hits:
        ok = False
        print(
            f"MISS: a negative prompt triggered {none_hits[0]['skill']} ({none_hits[0]['id']})",
            file=sys.stderr,
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
