import asyncio
from pathlib import Path

from agent_job_radar.agents.local_runtime import LocalDurableRuntime
from agent_job_radar.agents.runtime import AgentRunRequest
from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.infrastructure.db.repository import CURRENT_SCHEMA_REVISION, StateRepository


def test_dry_run_is_checkpointed_and_auditable(tmp_path: Path) -> None:
    paths, goal = initialize_application(tmp_path / "private")
    repository = StateRepository(paths.database)
    repository.initialize()
    runtime = LocalDurableRuntime(repository, paths.root)

    result = asyncio.run(runtime.run(AgentRunRequest(goal_id=goal.goal_id, dry_run=True)))

    assert result.run.status.value == "completed"
    assert result.completed_steps == ["observe", "plan", "persist", "report"]
    assert repository.latest_checkpoint(result.run.run_id).sequence == 4  # type: ignore[union-attr]
    assert len(repository.list_steps(result.run.run_id)) == 4
    assert result.report_path is not None
    assert Path(result.report_path).exists()
    assert repository.schema_revision() == CURRENT_SCHEMA_REVISION
    repository.close()

