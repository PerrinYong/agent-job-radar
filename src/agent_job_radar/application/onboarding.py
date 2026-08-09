from pathlib import Path

from agent_job_radar.domain.goal import AgentGoal
from agent_job_radar.domain.onboarding import OnboardingState
from agent_job_radar.infrastructure.state import StateStore
from agent_job_radar.infrastructure.workspace import WorkspacePaths, initialize_workspace


def initialize_application(workspace: Path | None = None) -> tuple[WorkspacePaths, AgentGoal]:
    paths = initialize_workspace(workspace)
    onboarding_path = paths.root / "state" / "onboarding.yaml"
    if not onboarding_path.exists():
        from agent_job_radar.application.conversation import OnboardingService

        OnboardingService(paths.root).save(OnboardingState())
    state = StateStore(paths.root)
    goal = state.load_goal()
    if goal is None:
        goal = AgentGoal()
        state.append_audit("workspace.initialized", {"schema_version": "1"})
    elif not state.goal_path.exists():
        state.append_audit("goal.migrated_from_sqlite", {"schema_version": "1"})
    state.save_goal(goal)
    return paths, goal
