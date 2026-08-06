# Data boundary

Public source code contains schemas and synthetic examples only. `agent-job-radar init`
creates the private workspace outside the current Git repository and refuses an unsafe
location. The workspace contains profiles, configuration, SQLite state, snapshots,
reports, imports, logs, and cache files.

Secrets do not belong in YAML or SQLite. A future secret provider will use the operating
system keyring. Traces store identifiers and structured metadata by default, not resumes
or raw job descriptions.

