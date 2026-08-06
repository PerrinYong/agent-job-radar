# Agent Job Radar

A local-first job-market intelligence project for candidates in mainland China, operated
directly through a Codex project session.

The repository works like a project-scoped skill. Codex reads `AGENTS.md`, uses the project
and external private workspace as context, then autonomously chooses native tools or the
optional Python CLI. Project scripts never start, embed, or orchestrate another Agent.

## Start

1. Clone the repository.
2. Add its root as the primary folder of a local ChatGPT/Codex project.
3. Start a new project chat.
4. Ask the Agent to initialize Agent Job Radar and keep all personal values outside Git.

Chinese guide: [README.zh-CN.md](README.zh-CN.md)

Conversation workflow: [docs/chat-workflow.zh-CN.md](docs/chat-workflow.zh-CN.md)

Human control plane: [docs/control-plane.zh-CN.md](docs/control-plane.zh-CN.md)

## Deterministic kernel

The current program code only provides capabilities that need repeatability: an external
private workspace, typed configuration, sanitized status, minimal Goal/audit state, report
delivery, and privacy checks. Planning, browsing, source selection, semantic analysis, and
report writing belong to the active Codex session.

Implemented notification providers include Gmail, NetEase 163, Outlook, Feishu, WeCom group
webhooks, and Telegram. Network source adapters, a built-in model runtime, fixed scoring, and
a dynamic dashboard are not implemented.

## Optional development tools

```bash
uv sync --extra dev
uv run agent-job-radar init
uv run agent-job-radar workspace status --json
uv run agent-job-radar doctor
uv run ruff check .
uv run mypy src
uv run pytest
uv run python scripts/pii_guard.py
```

Personal profiles and reports default to `%LOCALAPPDATA%\Agent Job Radar` on Windows and
`~/.local/share/agent-job-radar` on Linux/macOS. They are never stored in this repository.

Licensed under Apache-2.0.
