# Implemented architecture

The initial repository intentionally implements Milestone 0 only.

Human-facing behavior and control semantics are defined in
[`docs/control-plane.zh-CN.md`](../control-plane.zh-CN.md). This document describes the
implementation boundary and must not broaden that product contract.

```text
ChatGPT/Codex conversation
  -> CLI / future MCP
  -> Application services
     -> Local durable runtime
        -> Policy / tool registry
        -> SQLite repository
        -> Checkpoints and audit records
Private workspace (outside Git)
```

The runtime expresses the durable sequence `observe -> plan -> persist -> report` and
stores a checkpoint after each step. These deterministic control-plane nodes are the
stable seam for later `collect -> normalize -> verify -> score` workers. An LLM is not
required and never receives a database handle.

Not implemented yet: network collection, background service installation, semantic
analysis, notification delivery, MCP, and dynamic Web UI. Their directories and protocol
seams can be added without changing the domain models or repository contract.
