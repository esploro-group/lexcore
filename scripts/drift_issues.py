"""Open or update one GitHub issue per drifted corpus document (for workflows/drift.yml).

    python scripts/drift_issues.py drift.json --repo OWNER/NAME [--run-url URL] [--dry-run]

``drift.json`` is the output of ``lexcore fetch --all --json drift.json``. For each document with
status ``drift`` this finds the open issue labelled ``source-drift`` whose body carries the
document's marker (``<!-- lexcore-drift:<path> -->``) and updates it, or opens one. Documents the
source refused (HTTP 403 or 429, a bot challenge, robots.txt) or that failed to fetch are not
drift: they are listed in one issue labelled ``source-check`` ("check by hand").

It only reads the repository and writes issues (the workflow's GITHUB_TOKEN has ``issues: write``
and nothing else). It never changes the corpus: re-pinning is a reviewed pull request.
With ``--dry-run`` it prints what it would do and calls no GitHub API.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lexcore import drift, registry  # noqa: E402

DRIFT_LABEL = ("source-drift", "d93f0b", "The source text of a pinned document changed")
CHECK_LABEL = ("source-check", "fbca04", "A source refused the drift check; check by hand")
CHECK_MARKER = "<!-- lexcore-source-check -->"


def gh(*args: str, input: str | None = None) -> str:
    proc = subprocess.run(["gh", *args], input=input, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {proc.stderr.strip()}")
    return proc.stdout


def open_issues(repo: str, label: str) -> list[dict]:
    out = gh(
        "issue",
        "list",
        "-R",
        repo,
        "--label",
        label,
        "--state",
        "open",
        "--limit",
        "200",
        "--json",
        "number,title,body",
    )
    return json.loads(out or "[]")


def ensure_label(repo: str, label: tuple[str, str, str]) -> None:
    name, color, desc = label
    gh("label", "create", name, "-R", repo, "--color", color, "--description", desc, "--force")


def upsert(repo: str, label: str, marker: str, title: str, body: str, dry: bool) -> str:
    if dry:
        return f"would open or update an issue labelled {label}: {title}"
    existing = next((i for i in open_issues(repo, label) if marker in (i.get("body") or "")), None)
    if existing:
        gh(
            "issue",
            "edit",
            str(existing["number"]),
            "-R",
            repo,
            "--title",
            title,
            "--body-file",
            "-",
            input=body,
        )
        return f"updated #{existing['number']}: {title}"
    url = gh(
        "issue",
        "create",
        "-R",
        repo,
        "--title",
        title,
        "--label",
        label,
        "--body-file",
        "-",
        input=body,
    ).strip()
    return f"opened {url}: {title}"


def close_resolved(repo: str, results: list[drift.DocDrift], run_url: str, dry: bool) -> list[str]:
    unchanged = {drift.issue_marker(r): r for r in results if r.status == "unchanged"}
    if not unchanged:
        return []
    if dry:
        return [
            f"would comment on and close the source-drift issue for {r.path} "
            "(document unchanged again)"
            for r in unchanged.values()
        ]
    actions = []
    for issue in open_issues(repo, DRIFT_LABEL[0]):
        body = issue.get("body") or ""
        match = next((r for marker, r in unchanged.items() if marker in body), None)
        if not match:
            continue
        run = f" ({run_url})" if run_url else ""
        comment = (
            f"The latest check{run} found this document identical to its pinned hash "
            "again; closing."
        )
        gh("issue", "comment", str(issue["number"]), "-R", repo, "--body", comment)
        gh("issue", "close", str(issue["number"]), "-R", repo)
        actions.append(f"closed #{issue['number']}: {match.path} unchanged again")
    return actions


def close_check_issue(repo: str, run_url: str, dry: bool) -> list[str]:
    """Close the source-check issue once a run reaches every source again."""
    if dry:
        return ["would comment on and close the source-check issue (every source answered again)"]
    existing = next(
        (i for i in open_issues(repo, CHECK_LABEL[0]) if CHECK_MARKER in (i.get("body") or "")),
        None,
    )
    if not existing:
        return []
    run = f" ({run_url})" if run_url else ""
    comment = f"The latest check{run} reached every source again; closing."
    gh("issue", "comment", str(existing["number"]), "-R", repo, "--body", comment)
    gh("issue", "close", str(existing["number"]), "-R", repo)
    return [f"closed #{existing['number']}: every source answered again"]


def check_by_hand_body(docs: list[drift.DocDrift], run_url: str) -> str:
    w = [
        CHECK_MARKER,
        "The weekly source check could not compare these documents with their source. This is "
        "**not** evidence of drift: the source refused the request (HTTP 403 or 429, a bot "
        "challenge, robots.txt) or the fetch failed. Please check them by hand, or re-run the "
        "workflow later.",
        "",
    ]
    if run_url:
        w += [f"Check run: {run_url}", ""]
    w += [f"- `{d.path}` ({d.status}): {d.reason}" for d in docs]
    return "\n".join(w) + "\n"


def summary(results: list[drift.DocDrift]) -> str:
    rows = [
        "| document | status | changed | added | removed | note |",
        "|---|---|---:|---:|---:|---|",
    ]
    for r in results:
        rows.append(
            f"| `{r.path}` | {r.status} | {len(r.changed)} | {len(r.added)} | {len(r.removed)} "
            f"| {r.reason[:120]} |"
        )
    return "## Source drift check\n\n" + "\n".join(rows) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results", type=Path)
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--run-url", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if not a.dry_run and not a.repo:
        ap.error("--repo is required (or set GITHUB_REPOSITORY)")
    results = [drift.DocDrift(**d) for d in json.loads(a.results.read_text(encoding="utf-8"))]
    citers = registry.citers(ROOT)
    if not a.dry_run:
        ensure_label(a.repo, DRIFT_LABEL)
    actions = []
    for r in results:
        if r.status == "drift":
            body = drift.issue_body(r, citers, a.run_url)
            actions.append(
                upsert(
                    a.repo,
                    DRIFT_LABEL[0],
                    drift.issue_marker(r),
                    drift.issue_title(r),
                    body,
                    a.dry_run,
                )
            )
            if a.dry_run:
                print(body)
    actions += close_resolved(a.repo, results, a.run_url, a.dry_run)
    by_hand = [r for r in results if r.status in ("check_by_hand", "error")]
    if by_hand:
        if not a.dry_run:
            ensure_label(a.repo, CHECK_LABEL)
        body = check_by_hand_body(by_hand, a.run_url)
        title = f"Source check: {len(by_hand)} document(s) to check by hand"
        actions.append(upsert(a.repo, CHECK_LABEL[0], CHECK_MARKER, title, body, a.dry_run))
        if a.dry_run:
            print(body)
    else:
        actions += close_check_issue(a.repo, a.run_url, a.dry_run)
    text = summary(results)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text + "\n" + "\n".join(f"- {x}" for x in actions) + "\n")
    print(text)
    for x in actions:
        print(x)
    if not actions:
        print("no drift; nothing to report")
    return 0


if __name__ == "__main__":
    sys.exit(main())
