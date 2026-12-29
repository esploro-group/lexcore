# Architecture decision records

Architecture decision records for choices that affect lexcore's public package,
compatibility or long-term constraints. Each record states the context, decision,
consequences and when the decision should be revisited.

| ADR | Status | Decision |
| --- | --- | --- |
| [0001](0001-no-runtime-dependencies.md) | Accepted | Keep the root Lake package core-only, with no runtime dependencies; tooling dependencies stay in nested packages. |
