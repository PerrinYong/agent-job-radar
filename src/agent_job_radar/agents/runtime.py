from typing import Protocol

from pydantic import BaseModel, ConfigDict

from agent_job_radar.domain.goal import AgentGoal
from agent_job_radar.domain.run import AgentRun, RunTrigger


class GoalHandle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal_id: str
    status: str


class AgentRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal_id: str
    trigger: RunTrigger = RunTrigger.MANUAL
    dry_run: bool = False


class AgentRunResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run: AgentRun
    completed_steps: list[str]
    report_path: str | None = None


class ApprovalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: str
    approved: bool


class AgentRuntime(Protocol):
    async def start_goal(self, goal: AgentGoal) -> GoalHandle: ...

    async def run(self, request: AgentRunRequest) -> AgentRunResult: ...

    async def resume(self, run_id: str, decision: ApprovalDecision) -> AgentRunResult: ...

    async def cancel(self, run_id: str) -> None: ...

