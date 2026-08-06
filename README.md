# Agent Job Radar

A local-first job-market intelligence agent for candidates in mainland China, driven by
a durable goal rather than repeated manual searches.

You define facts, goals, constraints, permissions, and feedback. The agent is responsible
for discovery, deduplication, verification, analysis, change tracking, and evidence-backed
reports. It never submits applications or contacts recruiters automatically.

The normal user interface is a conversation inside a ChatGPT/Codex project rooted at this
repository. The agent conducts onboarding, confirms each stage, and uses the CLI as its
deterministic tool surface. Humans should not need to orchestrate routine CLI commands.

Chinese user guide: [README.zh-CN.md](README.zh-CN.md)  
Human control plane: [docs/control-plane.zh-CN.md](docs/control-plane.zh-CN.md)
Chat workflow: [docs/chat-workflow.zh-CN.md](docs/chat-workflow.zh-CN.md)

## Current status

**v0.1 / Milestone 0** implements the control-plane skeleton: an external private
workspace, typed configuration, durable Goal/Run/Step state, SQLite and Alembic,
checkpoints, policy and approval boundaries, local reports, CLI, audit records, and PII
checks.

Report delivery through Gmail, NetEase 163, and Outlook SMTP, plus Feishu, WeCom group
webhooks, and Telegram is implemented, including a one-shot scheduled Run entry point.
Network collection, the built-in background runner, semantic analysis, and the dynamic
dashboard are not implemented yet. `start --dry-run` validates the control plane without
accessing job sources.

## Developer and diagnostic quick start

```bash
uv sync --extra dev
uv run agent-job-radar init
uv run agent-job-radar workspace status --json
uv run agent-job-radar doctor
uv run agent-job-radar start --dry-run
uv run agent-job-radar agent status
```

Private data defaults to `%LOCALAPPDATA%\Agent Job Radar` on Windows and
`~/.local/share/agent-job-radar` on Linux/macOS. A workspace inside a Git repository is
rejected. The committed [`workspace-template/`](workspace-template/) documents the shape;
real resumes, personality, pursuits, targets, constraints, evidence, and reports are never
stored there or committed.

## Development

Developer architecture: [docs/development/architecture.md](docs/development/architecture.md)

```bash
uv run ruff check .
uv run mypy src
uv run pytest
uv run python scripts/pii_guard.py
```

Licensed under Apache-2.0. Design influences are documented in
[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).
