# Security policy

Do not open a public issue containing a resume, candidate profile, recruiter contact,
browser credential, job application history, private workspace archive, or raw trace.
Report security problems privately to the maintainers through the repository security
advisory channel.

The private workspace must remain outside every Git repository. External side effects
are denied by default, tool arguments are policy checked, and approval records bind the
run, tool, exact argument hash, policy version, and expiry.

Before sharing a reproduction, remove personal data and run:

```bash
uv run python scripts/pii_guard.py path/to/reproduction
```

