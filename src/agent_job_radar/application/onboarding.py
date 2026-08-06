from pathlib import Path

from agent_job_radar.domain.goal import AgentGoal
from agent_job_radar.infrastructure.db.repository import StateRepository
from agent_job_radar.infrastructure.workspace import WorkspacePaths, initialize_workspace


def initialize_application(
    workspace: Path | None = None, *, force: bool = False
) -> tuple[WorkspacePaths, AgentGoal]:
    paths = initialize_workspace(workspace, force=force)
    repository = StateRepository(paths.database)
    try:
        repository.initialize()
        goal = repository.get_current_goal()
        if goal is None:
            goal = AgentGoal()
            repository.save_goal(goal)
            repository.append_audit("workspace.initialized", {"schema_version": "1"})
        return paths, goal
    finally:
        repository.close()

