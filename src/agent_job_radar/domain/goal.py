from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from agent_job_radar.domain.common import new_id, utc_now


class GoalStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    COMPLETED = "completed"


class AgentGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal_id: str = Field(default_factory=lambda: new_id("goal"))
    objective: str = "持续发现并分析符合用户条件的求职机会"
    status: GoalStatus = GoalStatus.ACTIVE
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @model_validator(mode="before")
    @classmethod
    def ignore_legacy_runtime_fields(cls, data: object) -> object:
        if isinstance(data, dict):
            data = dict(data)
            for field in (
                "autonomy_level",
                "profile_version",
                "constraints_version",
                "policy_version",
                "schedule",
                "next_run_at",
            ):
                data.pop(field, None)
        return data
