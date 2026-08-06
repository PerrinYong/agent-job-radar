from pathlib import Path

from agent_job_radar.agents.policies import PolicyEngine
from agent_job_radar.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    ApprovalDecision,
    GoalHandle,
)
from agent_job_radar.agents.tools import RiskLevel
from agent_job_radar.application.notification import build_report_notification
from agent_job_radar.config.models import load_app_config
from agent_job_radar.config.notifications import load_notification_config
from agent_job_radar.domain.common import utc_now
from agent_job_radar.domain.goal import AgentGoal, GoalStatus
from agent_job_radar.domain.run import (
    AgentDecision,
    AgentRun,
    AgentStep,
    Checkpoint,
    PolicyResult,
    RunStatus,
    StepKind,
    StepStatus,
)
from agent_job_radar.infrastructure.db.repository import StateRepository
from agent_job_radar.infrastructure.notifications.service import NotificationService


class LocalDurableRuntime:
    """A no-LLM durable control-plane runtime used by Milestone 0."""

    STEP_ORDER = (StepKind.OBSERVE, StepKind.PLAN, StepKind.PERSIST, StepKind.REPORT)

    def __init__(
        self,
        repository: StateRepository,
        workspace: Path,
        notification_service: NotificationService | None = None,
    ) -> None:
        self.repository = repository
        self.workspace = workspace
        self.notification_service = notification_service

    async def start_goal(self, goal: AgentGoal) -> GoalHandle:
        goal.status = GoalStatus.ACTIVE
        goal.updated_at = utc_now()
        self.repository.save_goal(goal)
        self.repository.append_audit("goal.started", {"goal_id": goal.goal_id})
        return GoalHandle(goal_id=goal.goal_id, status=goal.status.value)

    async def run(self, request: AgentRunRequest) -> AgentRunResult:
        goal = self.repository.get_goal(request.goal_id)
        if goal is None:
            raise LookupError(f"Unknown goal: {request.goal_id}")
        if goal.status is GoalStatus.PAUSED:
            raise RuntimeError("Goal is paused; resume it before running")

        run = AgentRun(
            goal_id=goal.goal_id,
            trigger=request.trigger,
            status=RunStatus.RUNNING,
            dry_run=request.dry_run,
            started_at=utc_now(),
        )
        self.repository.save_run(run)
        self.repository.append_audit(
            "run.started",
            {"goal_id": goal.goal_id, "dry_run": request.dry_run},
            run_id=run.run_id,
        )

        completed: list[str] = []
        report_path: str | None = None
        try:
            for sequence, kind in enumerate(self.STEP_ORDER, start=1):
                step = AgentStep(
                    run_id=run.run_id,
                    kind=kind,
                    status=StepStatus.RUNNING,
                    started_at=utc_now(),
                )
                self.repository.save_step(step)
                state = self._state_for_step(kind, goal=goal, run=run)
                if kind is StepKind.REPORT:
                    report_path = self._write_report(goal, run, completed)
                    state["report_path"] = report_path
                    step.output_refs.append(report_path)
                    notification_state = await self._notify_report(
                        goal, run, Path(report_path)
                    )
                    state["notification"] = notification_state
                step.status = StepStatus.SUCCEEDED
                step.finished_at = utc_now()
                self.repository.save_step(step)
                checkpoint = Checkpoint(
                    run_id=run.run_id,
                    step_id=step.step_id,
                    sequence=sequence,
                    state=state,
                    policy_version=goal.policy_version,
                )
                self.repository.save_checkpoint(checkpoint)
                run.checkpoint_id = checkpoint.checkpoint_id
                self.repository.save_run(run)
                completed.append(kind.value)

            decision = AgentDecision(
                run_id=run.run_id,
                type="inspect",
                subject_id=goal.goal_id,
                rationale=(
                    "Dry-run plan completed without source access"
                    if request.dry_run
                    else "Control-plane wake-up completed; no source workers are registered"
                ),
                confidence=1.0,
                policy_result=PolicyResult.ALLOW,
                policy_version=goal.policy_version,
            )
            self.repository.save_decision(decision)
            run.status = RunStatus.COMPLETED
            run.finished_at = utc_now()
            self.repository.save_run(run)
            self.repository.append_audit(
                "run.completed", {"steps": completed}, run_id=run.run_id
            )
            return AgentRunResult(
                run=run, completed_steps=completed, report_path=report_path
            )
        except Exception as exc:
            run.status = RunStatus.FAILED
            run.finished_at = utc_now()
            run.error_code = type(exc).__name__
            self.repository.save_run(run)
            self.repository.append_audit(
                "run.failed", {"error_code": run.error_code}, run_id=run.run_id
            )
            raise

    def _state_for_step(
        self, kind: StepKind, *, goal: AgentGoal, run: AgentRun
    ) -> dict[str, object]:
        if kind is StepKind.OBSERVE:
            return {
                "goal_id": goal.goal_id,
                "profile_version": goal.profile_version,
                "constraints_version": goal.constraints_version,
                "policy_version": goal.policy_version,
            }
        if kind is StepKind.PLAN:
            return {
                "plan_version": run.plan_version,
                "mode": "dry_run" if run.dry_run else "control_plane_only",
                "registered_tasks": [],
                "stop_conditions": {"max_duration_seconds": run.budgets.max_duration_seconds},
            }
        if kind is StepKind.PERSIST:
            return {"local_state_committed": True, "external_side_effects": 0}
        return {"report_kind": "run_summary", "notification_sent": False}

    def _write_report(self, goal: AgentGoal, run: AgentRun, completed: list[str]) -> str:
        reports = self.workspace / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        path = reports / f"run-{run.run_id}.md"
        mode = "dry-run" if run.dry_run else "control-plane-only"
        body = (
            "# 求职雷达运行报告\n\n"
            "## 今日发现\n\n"
            "### S 级机会\n\n"
            "当前为 Milestone 0 控制面运行, 尚未接入真实岗位来源。\n\n"
            "## 匹配原因\n\n"
            "本轮没有可分析的真实岗位。\n\n"
            "## 风险与未知\n\n"
            "- 来源访问: `0`\n"
            "- 未核实事实: `0`\n"
            "- 权责与架构决策权: `unknown`\n\n"
            "## 建议核实\n\n"
            "真实来源接入后, 此处将列出需要向招聘方确认的问题。\n\n"
            "## 市场变化\n\n"
            "本轮没有市场数据。\n\n"
            "## 执行信息\n\n"
            f"- Goal: `{goal.goal_id}`\n"
            f"- Run: `{run.run_id}`\n"
            f"- 模式: `{mode}`\n"
            f"- 已完成步骤: `{', '.join(completed)}`\n"
            "- 外部动作: 仅按私有通知配置执行报告投递\n\n"
            "Milestone 1 将接入 collect → normalize → verify → score, 并沿用同一报告和"
            "通知链路。\n"
        )
        path.write_text(body, encoding="utf-8")
        return str(path)

    async def _notify_report(
        self, goal: AgentGoal, run: AgentRun, report_path: Path
    ) -> dict[str, object]:
        config = load_notification_config(self.workspace)
        if not config.enabled:
            return {"status": "disabled", "deliveries": []}
        if run.dry_run and not config.send_on_dry_run:
            return {"status": "skipped_dry_run", "deliveries": []}

        policy_config = load_app_config(self.workspace).policy
        evaluation = PolicyEngine(policy_config).evaluate(
            RiskLevel.SEND_NOTIFICATION,
            goal.autonomy_level,
        )
        if evaluation.result is not PolicyResult.ALLOW:
            return {
                "status": f"policy_{evaluation.result.value}",
                "deliveries": [],
            }

        service = self.notification_service or NotificationService(config)
        message = build_report_notification(config, run, report_path)
        deliveries = await service.send(message)
        serialized = [delivery.model_dump(mode="json") for delivery in deliveries]
        for delivery in deliveries:
            self.repository.append_audit(
                "notification.delivery",
                {
                    "channel_id": delivery.channel_id,
                    "provider": delivery.provider,
                    "success": delivery.success,
                    "error_code": delivery.error_code,
                },
                run_id=run.run_id,
            )
        status = (
            "delivered"
            if deliveries and all(item.success for item in deliveries)
            else "degraded"
        )
        return {"status": status, "deliveries": serialized}

    async def resume(self, run_id: str, decision: ApprovalDecision) -> AgentRunResult:
        run = self.repository.get_run(run_id)
        if run is None:
            raise LookupError(f"Unknown run: {run_id}")
        if run.status is not RunStatus.WAITING_APPROVAL:
            raise RuntimeError("Only a run waiting for approval can be resumed")
        raise NotImplementedError(
            "No Milestone 0 tool can enter waiting_approval; approval resume is reserved"
        )

    async def cancel(self, run_id: str) -> None:
        run = self.repository.get_run(run_id)
        if run is None:
            raise LookupError(f"Unknown run: {run_id}")
        if run.status in {RunStatus.COMPLETED, RunStatus.CANCELLED}:
            return
        run.status = RunStatus.CANCELLED
        run.finished_at = utc_now()
        self.repository.save_run(run)
        self.repository.append_audit("run.cancelled", {}, run_id=run.run_id)
