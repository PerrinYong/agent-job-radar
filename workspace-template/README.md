# Private workspace template

This committed directory documents the private-workspace shape. It contains no personal
values and is not itself the user's workspace.

`agent-job-radar init` creates the real directory outside the Git repository:

```text
Agent Job Radar/
├─ profile/
│  ├─ candidate.yaml      confirmed capabilities and experience
│  ├─ resume.md           private resume source
│  ├─ personality.yaml    working style, strengths, energizers, drainers
│  ├─ pursuits.yaml       values, long-term direction, impact and life goals
│  ├─ evidence.yaml       references supporting personal claims
│  └─ portfolio.yaml      selected public or private work
├─ config/
│  ├─ targets.yaml        target roles, locations and industries
│  ├─ constraints.yaml    hard constraints, soft preferences and unknowns
│  ├─ sources.yaml        permitted discovery sources and domains
│  ├─ policy.yaml         autonomy and approval rules
│  ├─ scoring.yaml        deterministic scoring weights
│  └─ notifications.yaml  notification policy
├─ state/                 SQLite, onboarding state and migrations
├─ snapshots/             raw evidence snapshots
├─ reports/               private reports
├─ imports/               manually imported job material
├─ logs/                  redacted local logs
└─ cache/                 disposable cache
```

Public schemas live in `src/agent_job_radar/domain/` and `src/agent_job_radar/config/`.
Re-running `init` creates missing files but never overwrites existing personal values.
Notification credentials are not workspace values: configuration references environment-variable
names, while SMTP passwords, webhooks, and bot tokens stay outside YAML and Git.
