from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from agent_job_radar.domain.common import new_id, utc_now


class RunTrigger(StrEnum):
    SCHEDULE = "schedule"
    EVENT = "event"
    MANUAL = "manual"
    RECOVERY = "recovery"


class RunStatus(StrEnum):
    PLANNED = "planned"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepKind(StrEnum):
    OBSERVE = "observe"
    PLAN = "plan"
    TOOL = "tool"
    VERIFY = "verify"
    DECIDE = "decide"
    PERSIST = "persist"
    REPORT = "report"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


class PolicyResult(StrEnum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


class RunBudget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_sources: int = Field(default=20, ge=0)
    max_model_calls: int = Field(default=20, ge=0)
    max_duration_seconds: int = Field(default=900, ge=1)


class AgentRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(default_factory=lambda: new_id("run"))
    goal_id: str
    trigger: RunTrigger = RunTrigger.MANUAL
    status: RunStatus = RunStatus.PLANNED
    plan_version: str = "control-plane-v1"
    checkpoint_id: str | None = None
    budgets: RunBudget = Field(default_factory=RunBudget)
    dry_run: bool = False
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    error_code: str | None = None


class AgentStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(default_factory=lambda: new_id("step"))
    run_id: str
    kind: StepKind
    status: StepStatus = StepStatus.PENDING
    input_refs: list[str] = Field(default_factory=list)
    output_refs: list[str] = Field(default_factory=list)
    retry_count: int = Field(default=0, ge=0)
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error_code: str | None = None


class AgentDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str = Field(default_factory=lambda: new_id("decision"))
    run_id: str
    type: str
    subject_id: str
    rationale: str
    evidence_refs: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    policy_result: PolicyResult
    policy_version: str
    created_at: datetime = Field(default_factory=utc_now)


class Checkpoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    checkpoint_id: str = Field(default_factory=lambda: new_id("checkpoint"))
    run_id: str
    step_id: str
    sequence: int = Field(ge=0)
    state: dict[str, Any] = Field(default_factory=dict)
    schema_version: str = "1"
    policy_version: str = "1"
    created_at: datetime = Field(default_factory=utc_now)

