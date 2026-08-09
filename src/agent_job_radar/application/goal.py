from pathlib import Path

from agent_job_radar.domain.common import utc_now
from agent_job_radar.domain.goal import AgentGoal, GoalStatus
from agent_job_radar.infrastructure.state import StateStore
from agent_job_radar.infrastructure.workspace import WorkspacePaths, require_workspace


class GoalService:
    def __init__(self, workspace: Path | None = None) -> None:
        self.paths: WorkspacePaths = require_workspace(workspace)
        self.state = StateStore(self.paths.root)

    def current(self) -> AgentGoal:
        goal = self.state.load_goal()
        if goal is None:
            raise LookupError("No Goal; run init first")
        return goal

    def set_status(self, status: GoalStatus) -> AgentGoal:
        goal = self.current()
        goal.status = status
        goal.updated_at = utc_now()
        self.state.save_goal(goal)
        self.state.append_audit("goal.status_changed", {"status": status.value})
        return goal
