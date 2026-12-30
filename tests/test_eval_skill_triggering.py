"""Tests for the skill-triggering eval script: stream parsing and the prompt set, no live run."""

from __future__ import annotations

import importlib.util
import json
import sys

from .conftest import REPO

_SPEC = importlib.util.spec_from_file_location(
    "eval_skill_triggering", REPO / "scripts/eval_skill_triggering.py"
)
assert _SPEC is not None and _SPEC.loader is not None
eval_skill = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = eval_skill
_SPEC.loader.exec_module(eval_skill)


def _stream(*events: dict) -> str:
    return "\n".join(json.dumps(e) for e in events) + "\n"


def test_read_events_skips_lines_outside_the_stream():
    text = '[claude-code:unrecognized_model] {"model":"x"}\n' + _stream(
        {"type": "system", "subtype": "init"}
    )
    events = eval_skill.read_events(text)
    assert [e.get("subtype") for e in events] == ["init"]


def test_summarize_stream_reads_the_skill_call_and_mcp_tools():
    text = _stream(
        {
            "type": "system",
            "subtype": "init",
            "model": "m",
            "claude_code_version": "1.2.3",
            "session_id": "s",
            "skills": ["lexcore:lexcore-cite", "other"],
        },
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "name": "Skill",
                        "input": {"skill": "lexcore:lexcore-cite"},
                    },
                    {
                        "type": "tool_use",
                        "name": "mcp__plugin_lexcore_lexcore__search_provisions",
                        "input": {},
                    },
                    {"type": "tool_use", "name": "Bash", "input": {}},
                ]
            },
        },
        {"type": "result", "subtype": "error_max_turns"},
    )
    summary = eval_skill.summarize_stream(eval_skill.read_events(text))
    assert summary["skills"] == ["lexcore:lexcore-cite"]
    assert summary["mcp_tools"] == ["mcp__plugin_lexcore_lexcore__search_provisions"]
    assert summary["tool_names"] == [
        "Skill",
        "mcp__plugin_lexcore_lexcore__search_provisions",
        "Bash",
    ]
    assert summary["model"] == "m"
    assert summary["claude_code_version"] == "1.2.3"
    assert summary["skills_available"] == 2
    assert summary["result_subtype"] == "error_max_turns"


def test_summarize_stream_with_no_skill_call():
    text = _stream({"type": "assistant", "message": {"content": [{"type": "text", "text": "hi"}]}})
    assert eval_skill.summarize_stream(eval_skill.read_events(text))["skills"] == []


def test_markdown_summary_counts_the_buckets():
    records = [
        {"id": "c1", "expected": "lexcore:lexcore-cite", "skill": "lexcore:lexcore-cite"},
        {"id": "c2", "expected": "lexcore:lexcore-cite", "skill": "lexcore:lexcore-formalise"},
        {"id": "c3", "expected": "lexcore:lexcore-cite", "skill": None},
        {"id": "n1", "expected": "none", "skill": None},
        {"id": "n2", "expected": "none", "skill": "lexcore:lexcore-cite"},
    ]
    table = eval_skill.markdown_summary(records)
    assert "| `lexcore:lexcore-cite` | 3 | 1 | 1 | 1 |" in table
    assert "| `none` | 2 | 1 | 1 | 0 |" in table


def test_prompt_set_is_complete():
    prompts = eval_skill.load_prompts(REPO / "evals/skill-triggering/prompts.jsonl")
    assert len(prompts) == 40
    assert len({p["id"] for p in prompts}) == 40
    by_expected: dict[str, list[str]] = {}
    for p in prompts:
        by_expected.setdefault(p["expected"], []).append(p["id"])
    assert by_expected["none"] == [f"none-{i:02d}" for i in range(1, 11)]
    for skill in eval_skill.BUCKETS[:-1]:
        assert len(by_expected[skill]) == 10
