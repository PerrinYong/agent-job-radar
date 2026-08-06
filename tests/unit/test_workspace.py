from pathlib import Path

import pytest

from agent_job_radar.infrastructure.workspace import (
    UnsafeWorkspaceError,
    initialize_workspace,
)


def test_initializes_private_workspace(tmp_path: Path) -> None:
    paths = initialize_workspace(tmp_path / "private")

    assert paths.marker.exists()
    assert (paths.root / "profile" / "candidate.yaml").exists()
    assert (paths.root / "config" / "policy.yaml").exists()
    assert not (paths.root / "profile" / "resume.md").exists()


def test_rejects_workspace_inside_git(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()

    with pytest.raises(UnsafeWorkspaceError):
        initialize_workspace(tmp_path / "private")

