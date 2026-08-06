# Security policy

Do not open a public issue containing a resume, candidate profile, recruiter contact,
browser credential, job application history, private workspace archive, or raw trace.
Report security problems privately to the maintainers through the repository security
advisory channel.

The private workspace must remain outside every Git repository. Credentials are referenced by
environment-variable name and never persisted in YAML or audit events. Report notification tools
only operate on files inside the private `reports/` directory and require an enabled private
configuration. The project provides no automatic application-submission capability.

Before sharing a reproduction, remove personal data and run:

```bash
uv run python scripts/pii_guard.py path/to/reproduction
```
