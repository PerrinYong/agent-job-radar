# Implemented architecture

## One runtime, one entry

```text
Human
  ↓ sends a goal
Codex project session                         Agent runtime
  ↓ automatically reads
AGENTS.md + repository docs + private state  Durable context and boundaries
  ↓ chooses when useful
Codex tools + agent-job-radar CLI             Optional capabilities
  ↓
Private workspace + external sources          Facts, evidence, state, reports
```

The repository is shaped like a project-level skill: the whole project supplies context and
capabilities, while `AGENTS.md` is the automatically discovered entry point. It does not embed
an Agent SDK or make a Python process call an Agent.

## First-principles boundary

Only four concerns belong in deterministic program code today:

1. keep personal data outside Git;
2. validate persisted configuration and sanitized status;
3. store the small amount of cross-session Goal and audit state currently used;
4. deliver an already-created report through explicitly configured providers.

Planning, source selection, browsing, semantic analysis, context assembly, report composition,
and recovery strategy belong to the active Codex session. They become program modules only when
repeatability or scale creates a demonstrated need.

## Current modules

| Module | Current responsibility |
|---|---|
| `application/` | initialization, status summaries, Goal changes, report composition |
| `config/` | private YAML schemas and loading |
| `domain/` | small framework-independent profile, onboarding, and Goal models |
| `infrastructure/` | private workspace, small file-backed state, notification providers |
| `interfaces/cli/` | optional deterministic commands the Agent may call |

There is deliberately no Python `AgentRuntime`, fixed Agent loop, scheduler, source registry, or
placeholder MCP layer. Codex already provides the Agent loop and tools. Adding parallel runtime
machinery would duplicate the control plane and reduce autonomy.

## Change test

Before adding code, ask:

1. Can the Agent do this safely with an existing Codex or project tool?
2. Must the behavior be deterministic across sessions?
3. Is it enforcing a real invariant or only predicting a future architecture?

If the first answer is yes, or the last answer is “future architecture,” do not add the code.
