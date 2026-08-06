import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker

from agent_job_radar.domain.approval import ApprovalRequest
from agent_job_radar.domain.common import new_id, utc_now
from agent_job_radar.domain.goal import AgentGoal, GoalStatus
from agent_job_radar.domain.run import AgentDecision, AgentRun, AgentStep, Checkpoint
from agent_job_radar.infrastructure.db.models import (
    ApprovalRow,
    AuditEventRow,
    Base,
    CheckpointRow,
    DecisionRow,
    GoalRow,
    RunRow,
    StepRow,
)

CURRENT_SCHEMA_REVISION = "0001_control_plane"


class StateRepository:
    """Deterministic persistence boundary for control-plane state."""

    def __init__(self, database_path: Path) -> None:
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self.database_path = database_path
        self.engine = create_engine(f"sqlite:///{database_path.as_posix()}")
        self._install_sqlite_pragmas(self.engine)
        self._sessions = sessionmaker(self.engine, expire_on_commit=False)

    @staticmethod
    def _install_sqlite_pragmas(engine: Engine) -> None:
        @event.listens_for(engine, "connect")
        def configure(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    def initialize(self) -> None:
        Base.metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE IF NOT EXISTS alembic_version ("
                "version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
            )
            revision = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version LIMIT 1"
            ).scalar_one_or_none()
            if revision is None:
                connection.exec_driver_sql(
                    "INSERT INTO alembic_version (version_num) VALUES (?)",
                    (CURRENT_SCHEMA_REVISION,),
                )
            elif revision != CURRENT_SCHEMA_REVISION:
                raise RuntimeError(
                    f"Unsupported database revision {revision}; expected {CURRENT_SCHEMA_REVISION}"
                )

    def close(self) -> None:
        self.engine.dispose()

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self._sessions.begin() as session:
            yield session

    def save_goal(self, goal: AgentGoal) -> None:
        with self.session() as session:
            row = session.get(GoalRow, goal.goal_id)
            if row is None:
                row = GoalRow(
                    goal_id=goal.goal_id,
                    status=goal.status.value,
                    updated_at=goal.updated_at,
                    payload=goal.model_dump_json(),
                )
                session.add(row)
            else:
                row.status = goal.status.value
                row.updated_at = goal.updated_at
                row.payload = goal.model_dump_json()

    def get_goal(self, goal_id: str) -> AgentGoal | None:
        with self.session() as session:
            row = session.get(GoalRow, goal_id)
            return AgentGoal.model_validate_json(row.payload) if row else None

    def get_current_goal(self) -> AgentGoal | None:
        with self.session() as session:
            query = (
                select(GoalRow)
                .where(GoalRow.status.in_([GoalStatus.ACTIVE.value, GoalStatus.PAUSED.value]))
                .order_by(GoalRow.updated_at.desc())
                .limit(1)
            )
            row = session.scalar(query)
            return AgentGoal.model_validate_json(row.payload) if row else None

    def save_run(self, run: AgentRun) -> None:
        with self.session() as session:
            row = session.get(RunRow, run.run_id)
            if row is None:
                row = RunRow(
                    run_id=run.run_id,
                    goal_id=run.goal_id,
                    status=run.status.value,
                    created_at=run.created_at,
                    payload=run.model_dump_json(),
                )
                session.add(row)
            else:
                row.status = run.status.value
                row.payload = run.model_dump_json()

    def get_run(self, run_id: str) -> AgentRun | None:
        with self.session() as session:
            row = session.get(RunRow, run_id)
            return AgentRun.model_validate_json(row.payload) if row else None

    def get_latest_run(self, goal_id: str) -> AgentRun | None:
        with self.session() as session:
            query = (
                select(RunRow)
                .where(RunRow.goal_id == goal_id)
                .order_by(RunRow.created_at.desc())
                .limit(1)
            )
            row = session.scalar(query)
            return AgentRun.model_validate_json(row.payload) if row else None

    def save_step(self, step: AgentStep) -> None:
        with self.session() as session:
            row = session.get(StepRow, step.step_id)
            if row is None:
                row = StepRow(
                    step_id=step.step_id,
                    run_id=step.run_id,
                    kind=step.kind.value,
                    status=step.status.value,
                    payload=step.model_dump_json(),
                )
                session.add(row)
            else:
                row.status = step.status.value
                row.payload = step.model_dump_json()

    def list_steps(self, run_id: str) -> list[AgentStep]:
        with self.session() as session:
            rows = session.scalars(select(StepRow).where(StepRow.run_id == run_id)).all()
            return [AgentStep.model_validate_json(row.payload) for row in rows]

    def save_decision(self, decision: AgentDecision) -> None:
        with self.session() as session:
            session.merge(
                DecisionRow(
                    decision_id=decision.decision_id,
                    run_id=decision.run_id,
                    created_at=decision.created_at,
                    payload=decision.model_dump_json(),
                )
            )

    def save_approval(self, approval: ApprovalRequest) -> None:
        with self.session() as session:
            session.merge(
                ApprovalRow(
                    approval_id=approval.approval_id,
                    run_id=approval.run_id,
                    status=approval.status.value,
                    expires_at=approval.expires_at,
                    payload=approval.model_dump_json(),
                )
            )

    def list_pending_approvals(self) -> list[ApprovalRequest]:
        with self.session() as session:
            rows = session.scalars(
                select(ApprovalRow).where(ApprovalRow.status == "pending")
            ).all()
            return [ApprovalRequest.model_validate_json(row.payload) for row in rows]

    def save_checkpoint(self, checkpoint: Checkpoint) -> None:
        with self.session() as session:
            session.add(
                CheckpointRow(
                    checkpoint_id=checkpoint.checkpoint_id,
                    run_id=checkpoint.run_id,
                    step_id=checkpoint.step_id,
                    sequence=checkpoint.sequence,
                    created_at=checkpoint.created_at,
                    payload=checkpoint.model_dump_json(),
                )
            )

    def latest_checkpoint(self, run_id: str) -> Checkpoint | None:
        with self.session() as session:
            query = (
                select(CheckpointRow)
                .where(CheckpointRow.run_id == run_id)
                .order_by(CheckpointRow.sequence.desc())
                .limit(1)
            )
            row = session.scalar(query)
            return Checkpoint.model_validate_json(row.payload) if row else None

    def append_audit(
        self, event_type: str, payload: dict[str, object], *, run_id: str | None = None
    ) -> None:
        with self.session() as session:
            session.add(
                AuditEventRow(
                    event_id=new_id("event"),
                    run_id=run_id,
                    event_type=event_type,
                    created_at=utc_now(),
                    payload=json.dumps(payload, ensure_ascii=False, sort_keys=True),
                )
            )

    def health_check(self) -> tuple[bool, str]:
        try:
            with self.engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1")
            return True, "SQLite connection succeeded"
        except Exception as exc:  # pragma: no cover - driver/system failures
            return False, f"SQLite connection failed: {type(exc).__name__}"

    def schema_revision(self) -> str | None:
        with self.engine.connect() as connection:
            return connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version LIMIT 1"
            ).scalar_one_or_none()
