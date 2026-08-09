import json
import sqlite3
from pathlib import Path

from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.domain.goal import AgentGoal, GoalStatus
from agent_job_radar.infrastructure.state import StateStore


def test_state_store_persists_goal_and_audit_as_plain_files(tmp_path: Path) -> None:
    workspace = tmp_path / "private"
    store = StateStore(workspace)
    goal = AgentGoal(objective="Synthetic objective", status=GoalStatus.PAUSED)

    store.save_goal(goal)
    store.append_audit("synthetic.event", {"success": True})

    assert store.load_goal() == goal
    event = json.loads(store.audit_path.read_text(encoding="utf-8"))
    assert event["event_type"] == "synthetic.event"
    assert event["payload"] == {"success": True}


def test_init_migrates_goal_from_legacy_sqlite(tmp_path: Path) -> None:
    workspace = tmp_path / "private"
    state_directory = workspace / "state"
    state_directory.mkdir(parents=True)
    legacy_goal = AgentGoal(objective="Legacy synthetic objective")
    database = state_directory / "agent-job-radar.sqlite"
    with sqlite3.connect(database) as connection:
        connection.execute(
            "CREATE TABLE agent_goals (payload TEXT, status TEXT, updated_at TEXT)"
        )
        connection.execute(
            "INSERT INTO agent_goals VALUES (?, ?, ?)",
            (legacy_goal.model_dump_json(), "active", legacy_goal.updated_at.isoformat()),
        )

    _, migrated_goal = initialize_application(workspace)

    assert migrated_goal.objective == "Legacy synthetic objective"
    assert StateStore(workspace).goal_path.is_file()
    assert "goal.migrated_from_sqlite" in StateStore(workspace).audit_path.read_text(
        encoding="utf-8"
    )
