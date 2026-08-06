from pathlib import Path

from agent_job_radar.domain.common import utc_now
from agent_job_radar.domain.goal import AgentGoal, GoalStatus
from agent_job_radar.infrastructure.db.repository import StateRepository
from agent_job_radar.infrastructure.workspace import WorkspacePaths, require_workspace


class ControlService:
    def __init__(self, workspace: Path | None = None) -> None:
        self.paths: WorkspacePaths = require_workspace(workspace)
        self.repository = StateRepository(self.paths.database)
        self.repository.initialize()

    def close(self) -> None:
        self.repository.close()

    def current_goal(self) -> AgentGoal:
        goal = self.repository.get_current_goal()
        if goal is None:
            raise LookupError("No active or paused goal; run init first")
        return goal

    def set_goal_status(self, status: GoalStatus) -> AgentGoal:
        goal = self.current_goal()
        goal.status = status
        goal.updated_at = utc_now()
        self.repository.save_goal(goal)
        self.repository.append_audit("goal.status_changed", {"status": status.value})
        return goal
