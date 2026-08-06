# Generic external-agent bridge

An external agent should use this repository as a governed tool, not as an invitation to
edit private state freely.

## Required sequence

1. Read `/AGENTS.md`, `/docs/chat-workflow.zh-CN.md`, and the human control plane.
2. Resolve the workspace and read sanitized workspace/onboarding status.
3. Continue only the current conversation stage and wait for explicit confirmation.
4. Run `agent-job-radar doctor` against the selected private workspace.
5. Load only the profile and constraints needed for the requested operation.
6. State the Goal, budget, source scope, autonomy level, and stopping conditions.
7. Call the CLI or future MCP tools. Never modify SQLite directly.
8. Return evidence references, unknowns, failures, and checkpoint/run identifiers.

The bridge is intentionally a thin pointer. Product policy and business rules remain in
the core project and are not copied into vendor-specific prompts.
