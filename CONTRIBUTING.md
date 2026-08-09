# Contributing

Use Python 3.12 or newer and `uv`. The Codex project session is the Agent runtime; do not add
an embedded Agent SDK, fixed Agent loop, or speculative tool abstraction without a demonstrated
current need. Keep deterministic tools independent from a specific model provider.

Documentation is part of the control plane. Keep `README.zh-CN.md` understandable in one
minute, keep `docs/control-plane.zh-CN.md` aligned with actual behavior, and separate
implemented capabilities from roadmap capabilities. Explain user outcomes before internal
frameworks. `AGENTS.md` is the project entry point and must stay concise enough to load reliably.

All fixtures and examples must be visibly synthetic. Never commit a private workspace,
resume, contact detail, cookie, token, private state file, report, or local absolute path.

Before submitting a change, run:

```bash
uv run ruff check .
uv run mypy src
uv run pytest
uv run python scripts/pii_guard.py
```
