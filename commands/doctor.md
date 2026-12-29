---
description: Check that lexcore and its MCP server are installed and answering
allowed-tools: Bash(command -v lexcore)
---

Check the lexcore setup and report each step as ok or failed, with the fix for anything that failed:

1. Run `command -v lexcore`. If it is missing, the fix is `uv tool install git+https://github.com/esploro-group/lexcore` (or `uv tool install /path/to/a/lexcore/clone`), then restart the session. Stop here if it is missing.
2. Check that the lexcore MCP tools are available to you (`get_provision`, `search_provisions`, `list_observations`, `check_marker_coverage`, `coverage_summary`, `drift_status`, `diff_versions`). If not, suggest `/mcp` to see the server's status.
3. Call `get_provision` with id `legislation-uk:ukpga/2000/8/section/21(3)`. Report `sha256` and `sha256_verified` (it must be `true`).
4. Call `coverage_summary` and report the totals.
5. Call `drift_status` and report how many documents are stale.
