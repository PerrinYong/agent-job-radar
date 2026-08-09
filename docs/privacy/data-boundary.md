# Data boundary

Public source code contains schemas and empty synthetic defaults only. `agent-job-radar init`
creates the private workspace outside the current Git repository and refuses an unsafe
location. The workspace contains profiles, configuration, small state files, snapshots,
reports, imports, logs, and cache files.

The repository commits `workspace-template/`, Pydantic schemas, and documentation of the
shape. The real values for resume, personality, pursuits, targets, constraints, evidence,
portfolio, feedback, reports, and state belong only to the external workspace. Re-running
initialization is additive and must never overwrite an existing personal file.

Secrets do not belong in workspace configuration or state files. Notification configuration
stores environment-variable names, never SMTP authorization codes, bot tokens, or webhook URLs.
Audit events store identifiers and safe status metadata, not resumes, raw reports, credentials,
or provider exception text.

"Local-first" describes file persistence, not the transport policy of an external model
provider. Information typed into a ChatGPT/Codex conversation is handled under that
service and account's data controls. Conversational onboarding must disclose this before
collecting profile data, minimize sensitive fields, and offer a compatible local-model
path when stronger locality is required.

Report notifications are explicit external transfers performed by an optional tool after the
Codex Agent has saved the report. Once enabled, the selected report content leaves the local
workspace and is governed by the destination provider. Secrets
remain environment references; delivery logs contain channel IDs and safe error codes,
not SMTP passwords, webhook URLs, bot tokens, or raw provider exceptions.
