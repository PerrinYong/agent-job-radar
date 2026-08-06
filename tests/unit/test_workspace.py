from pathlib import Path

import pytest

from agent_job_radar.domain.goal import AgentGoal
from agent_job_radar.infrastructure.workspace import (
    UnsafeWorkspaceError,
    initialize_workspace,
)


def test_initializes_private_workspace(tmp_path: Path) -> None:
    paths = initialize_workspace(tmp_path / "private")

    assert paths.marker.exists()
    assert (paths.root / "profile" / "candidate.yaml").exists()
    assert (paths.root / "profile" / "resume.md").exists()
    assert (paths.root / "profile" / "personality.yaml").exists()
    assert (paths.root / "profile" / "pursuits.yaml").exists()
    assert (paths.root / "profile" / "evidence.yaml").exists()
    assert (paths.root / "profile" / "portfolio.yaml").exists()
    assert (paths.root / "config" / "policy.yaml").exists()


def test_reinitialization_never_overwrites_private_values(tmp_path: Path) -> None:
    paths = initialize_workspace(tmp_path / "private")
    resume = paths.root / "profile" / "resume.md"
    resume.write_text("private synthetic resume marker", encoding="utf-8")

    initialize_workspace(paths.root)

    assert resume.read_text(encoding="utf-8") == "private synthetic resume marker"


def test_rejects_workspace_inside_git(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()

    with pytest.raises(UnsafeWorkspaceError):
        initialize_workspace(tmp_path / "private")


def test_goal_ignores_legacy_embedded_runtime_fields() -> None:
    goal = AgentGoal.model_validate(
        {
            "objective": "Synthetic objective",
            "autonomy_level": "L2",
            "profile_version": "1",
            "constraints_version": "1",
            "policy_version": "1",
            "schedule": {"type": "hybrid"},
            "next_run_at": None,
        }
    )

    assert goal.objective == "Synthetic objective"
    assert "schedule" not in goal.model_dump()
