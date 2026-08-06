# Contributing

Use Python 3.12 or newer and `uv`. Keep domain and application code independent from any
specific model or agent SDK. Workers return structured proposals; only application
services commit state.

Documentation is part of the control plane. Keep `README.zh-CN.md` understandable in one
minute, keep `docs/control-plane.zh-CN.md` aligned with actual behavior, and separate
implemented capabilities from roadmap capabilities. Explain user outcomes before internal
frameworks.

All fixtures and examples must be visibly synthetic. Never commit a private workspace,
resume, contact detail, cookie, token, SQLite database, report, or local absolute path.

Before submitting a change, run:

```bash
uv run ruff check .
uv run mypy src
uv run pytest
uv run python scripts/pii_guard.py
```
