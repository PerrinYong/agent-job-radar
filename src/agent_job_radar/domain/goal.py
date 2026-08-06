from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from agent_job_radar.domain.common import AutonomyLevel, new_id, utc_now


class GoalStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    COMPLETED = "completed"


class GoalSchedule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str = "hybrid"
    cron: str = "0 10 * * *"
    event_triggers: list[str] = Field(
        default_factory=lambda: ["inbox_imported", "source_recovered", "user_feedback"]
    )


class AgentGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal_id: str = Field(default_factory=lambda: new_id("goal"))
    objective: str = "持续发现并分析符合用户条件的求职机会"
    status: GoalStatus = GoalStatus.ACTIVE
    autonomy_level: AutonomyLevel = AutonomyLevel.LOCAL_WRITE
    profile_version: str = "1"
    constraints_version: str = "1"
    policy_version: str = "1"
    schedule: GoalSchedule = Field(default_factory=GoalSchedule)
    next_run_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

