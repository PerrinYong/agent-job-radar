# Generic external-agent bridge

An external agent should use this repository as a governed tool, not as an invitation to
edit private state freely.

## Required sequence

1. Read `/AGENTS.md` and `/docs/control-plane.zh-CN.md`.
2. Run `agent-job-radar doctor` against the selected private workspace.
3. Load only the profile and constraints needed for the requested operation.
4. State the Goal, budget, source scope, autonomy level, and stopping conditions.
5. Call the CLI or future MCP tools. Never modify SQLite directly.
6. Return evidence references, unknowns, failures, and checkpoint/run identifiers.

The bridge is intentionally a thin pointer. Product policy and business rules remain in
the core project and are not copied into vendor-specific prompts.

