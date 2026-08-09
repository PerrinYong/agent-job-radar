import json
import sqlite3
from pathlib import Path

import yaml

from agent_job_radar.domain.common import new_id, utc_now
from agent_job_radar.domain.goal import AgentGoal


class StateStore:
    """Small file-backed state store for values shared across Agent sessions."""

    def __init__(self, workspace: Path) -> None:
        self.directory = workspace / "state"
        self.goal_path = self.directory / "goal.yaml"
        self.audit_path = self.directory / "audit.jsonl"
        self.legacy_database = self.directory / "agent-job-radar.sqlite"

    def load_goal(self) -> AgentGoal | None:
        if self.goal_path.exists():
            raw = yaml.safe_load(self.goal_path.read_text(encoding="utf-8"))
            return AgentGoal.model_validate(raw or {})
        return self._load_legacy_goal()

    def save_goal(self, goal: AgentGoal) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = self.goal_path.with_suffix(".yaml.tmp")
        temporary.write_text(
            yaml.safe_dump(
                goal.model_dump(mode="json"), allow_unicode=True, sort_keys=False
            ),
            encoding="utf-8",
        )
        temporary.replace(self.goal_path)

    def append_audit(self, event_type: str, payload: dict[str, object]) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        event = {
            "event_id": new_id("event"),
            "event_type": event_type,
            "created_at": utc_now().isoformat(),
            "payload": payload,
        }
        with self.audit_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")

    def health_check(self) -> tuple[bool, str]:
        try:
            goal = self.load_goal()
        except (OSError, ValueError, sqlite3.Error, yaml.YAMLError) as exc:
            return False, f"Goal state failed validation: {type(exc).__name__}"
        return (goal is not None, "Goal state validated" if goal else "Goal state missing")

    def _load_legacy_goal(self) -> AgentGoal | None:
        if not self.legacy_database.exists():
            return None
        with sqlite3.connect(self.legacy_database) as connection:
            row = connection.execute(
                "SELECT payload FROM agent_goals "
                "WHERE status IN ('active', 'paused') "
                "ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()
        return AgentGoal.model_validate_json(row[0]) if row else None
