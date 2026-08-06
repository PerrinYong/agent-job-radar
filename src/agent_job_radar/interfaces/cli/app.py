import asyncio
import json
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

from agent_job_radar import __version__
from agent_job_radar.agents.policies import PolicyEngine
from agent_job_radar.agents.tools import RiskLevel
from agent_job_radar.application.control import ControlService
from agent_job_radar.application.conversation import OnboardingService, get_workspace_summary
from agent_job_radar.application.doctor import run_doctor
from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.config.models import load_app_config
from agent_job_radar.config.notifications import load_notification_config
from agent_job_radar.domain.goal import GoalStatus
from agent_job_radar.domain.onboarding import OnboardingStage
from agent_job_radar.domain.run import RunTrigger
from agent_job_radar.infrastructure.notifications.base import NotificationMessage
from agent_job_radar.infrastructure.notifications.service import NotificationService
from agent_job_radar.infrastructure.workspace import UnsafeWorkspaceError

app = typer.Typer(
    name="agent-job-radar",
    help="Local-first, durable job market intelligence control plane.",
    no_args_is_help=True,
)
agent_app = typer.Typer(help="Inspect and control the durable Agent Goal.")
run_app = typer.Typer(help="Run control-plane wake-ups.")
source_app = typer.Typer(help="Inspect configured source contracts.")
workspace_app = typer.Typer(help="Inspect sanitized private-workspace state for an Agent.")
onboarding_app = typer.Typer(help="Persist conversational onboarding confirmations.")
notification_app = typer.Typer(help="Inspect and explicitly test report notifications.")
app.add_typer(agent_app, name="agent")
app.add_typer(run_app, name="run")
app.add_typer(source_app, name="source")
app.add_typer(workspace_app, name="workspace")
app.add_typer(onboarding_app, name="onboarding")
app.add_typer(notification_app, name="notification")

WorkspaceOption = Annotated[
    Path | None,
    typer.Option("--workspace", help="Private workspace; defaults to platform data directory."),
]


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def root(
    version: Annotated[
        bool | None,
        typer.Option("--version", callback=_version_callback, is_eager=True),
    ] = None,
) -> None:
    """Agent Job Radar keeps personal data outside the source repository."""


@app.command("init")
def init_command(
    workspace: WorkspaceOption = None,
) -> None:
    """Create the private workspace, initial Goal, configuration, and SQLite state."""
    try:
        paths, goal = initialize_application(workspace)
    except UnsafeWorkspaceError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo("档案已创建")
    typer.echo(f"目标已创建: {goal.goal_id}")
    typer.echo("来源已启用: manual-url, manual-content")
    typer.echo(f"私有工作区: {paths.root}")
    typer.echo("下一步: agent-job-radar start --dry-run")


@app.command("start")
def start_command(
    workspace: WorkspaceOption = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Plan and checkpoint without source access.")
    ] = False,
) -> None:
    """Start or resume the Goal and execute its initial wake-up."""
    service = ControlService(workspace)
    try:
        service.set_goal_status(GoalStatus.ACTIVE)
        result = service.run_once(dry_run=dry_run, trigger=RunTrigger.MANUAL)
        goal = service.current_goal()
        typer.echo(f"Goal: {goal.goal_id} ({goal.status.value})")
        typer.echo(f"Run: {result.run.run_id} ({result.run.status.value})")
        typer.echo(f"Steps: {', '.join(result.completed_steps)}")
        typer.echo("Source access: 0 (Milestone 0 control plane)")
        if goal.next_run_at:
            typer.echo(f"Next wake-up: {goal.next_run_at.isoformat()}")
    finally:
        service.close()


@app.command("scan")
def scan_command(workspace: WorkspaceOption = None) -> None:
    """Compatibility entry point for a single control-plane run."""
    _run_once(workspace, dry_run=False, trigger=RunTrigger.MANUAL)


@run_app.command("once")
def run_once_command(
    workspace: WorkspaceOption = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    trigger: Annotated[
        RunTrigger,
        typer.Option(help="Run trigger; schedulers should use 'schedule'."),
    ] = RunTrigger.MANUAL,
) -> None:
    """Execute one immediate wake-up."""
    _run_once(workspace, dry_run=dry_run, trigger=trigger)


def _run_once(
    workspace: Path | None, *, dry_run: bool, trigger: RunTrigger
) -> None:
    service = ControlService(workspace)
    try:
        result = service.run_once(dry_run=dry_run, trigger=trigger)
        typer.echo(f"Run {result.run.run_id}: {result.run.status.value}")
        typer.echo(f"Checkpointed steps: {', '.join(result.completed_steps)}")
        if result.report_path:
            typer.echo(f"Report: {result.report_path}")
    finally:
        service.close()


@agent_app.command("status")
def status_command(workspace: WorkspaceOption = None) -> None:
    """Show the Goal and latest durable Run."""
    service = ControlService(workspace)
    try:
        goal = service.current_goal()
        latest = service.repository.get_latest_run(goal.goal_id)
        typer.echo(f"Goal: {goal.goal_id}")
        typer.echo(f"Status: {goal.status.value}")
        typer.echo(f"Autonomy: {goal.autonomy_level.value}")
        typer.echo(f"Policy version: {goal.policy_version}")
        next_wakeup = goal.next_run_at.isoformat() if goal.next_run_at else "not set"
        typer.echo(f"Next wake-up: {next_wakeup}")
        latest_text = (
            f"{latest.run_id} ({latest.status.value})" if latest else "none"
        )
        typer.echo(f"Latest run: {latest_text}")
        approvals = service.repository.list_pending_approvals()
        typer.echo(f"Pending approvals: {len(approvals)}")
    finally:
        service.close()


@agent_app.command("pause")
def pause_command(workspace: WorkspaceOption = None) -> None:
    service = ControlService(workspace)
    try:
        goal = service.set_goal_status(GoalStatus.PAUSED)
        typer.echo(f"Goal paused: {goal.goal_id}")
    finally:
        service.close()


@agent_app.command("resume")
def resume_command(workspace: WorkspaceOption = None) -> None:
    service = ControlService(workspace)
    try:
        goal = service.set_goal_status(GoalStatus.ACTIVE)
        typer.echo(f"Goal resumed: {goal.goal_id}")
    finally:
        service.close()


@agent_app.command("approvals")
def approvals_command(workspace: WorkspaceOption = None) -> None:
    service = ControlService(workspace)
    try:
        approvals = service.repository.list_pending_approvals()
        if not approvals:
            typer.echo("No pending approvals")
        for approval in approvals:
            expiry = approval.expires_at.isoformat()
            typer.echo(f"{approval.approval_id} {approval.tool_name} expires={expiry}")
    finally:
        service.close()


@app.command("doctor")
def doctor_command(workspace: WorkspaceOption = None) -> None:
    """Validate runtime, privacy boundary, configuration, and SQLite."""
    results = run_doctor(workspace)
    for result in results:
        typer.echo(f"{'PASS' if result.passed else 'FAIL'} {result.name}: {result.detail}")
    if not all(result.passed for result in results):
        raise typer.Exit(1)


@source_app.command("list")
def source_list_command(workspace: WorkspaceOption = None) -> None:
    """List enabled source identifiers; adapters land in Milestone 1."""
    from agent_job_radar.config.models import load_app_config
    from agent_job_radar.infrastructure.workspace import require_workspace

    paths = require_workspace(workspace)
    config = load_app_config(paths.root)
    for source_id in config.sources.enabled:
        typer.echo(f"{source_id}\tconfigured (adapter pending Milestone 1)")


@workspace_app.command("status")
def workspace_status_command(
    workspace: WorkspaceOption = None,
    json_output: Annotated[
        bool, typer.Option("--json", help="Emit structured output for an external Agent.")
    ] = False,
) -> None:
    """Show completion counts and control state without profile values."""
    summary = get_workspace_summary(workspace)
    if json_output:
        typer.echo(summary.model_dump_json(indent=2))
        return
    typer.echo(f"Onboarding: {summary.onboarding_stage.value}")
    typer.echo(f"Complete: {str(summary.onboarding_complete).lower()}")
    typer.echo(f"Profile facts: {sum(summary.profile_fact_counts.values())}")
    typer.echo(f"Target roles: {summary.target_counts['role_families']}")
    typer.echo(f"Hard constraints: {summary.constraint_counts['hard']}")
    typer.echo(f"Enabled sources: {summary.enabled_source_count}")
    typer.echo(
        "Notifications: "
        f"{'enabled' if summary.notifications_enabled else 'disabled'} "
        f"({summary.notification_channel_count} channels)"
    )
    typer.echo(f"Goal: {summary.goal_status or 'not created'}")
    typer.echo(f"Next action: {summary.next_action}")


@onboarding_app.command("status")
def onboarding_status_command(
    workspace: WorkspaceOption = None,
    json_output: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show the persisted stage of conversational initialization."""
    state = OnboardingService(workspace).load()
    if json_output:
        typer.echo(state.model_dump_json(indent=2))
        return
    typer.echo(f"Current stage: {state.current_stage.value}")
    typer.echo(
        "Confirmed: "
        + (", ".join(stage.value for stage in state.completed_stages) or "none")
    )
    typer.echo(f"Complete: {str(state.is_complete).lower()}")


@onboarding_app.command("confirm")
def onboarding_confirm_command(
    stage: Annotated[OnboardingStage, typer.Argument(help="Stage explicitly confirmed by user.")],
    workspace: WorkspaceOption = None,
) -> None:
    """Record user confirmation; the Agent must not call this speculatively."""
    try:
        state = OnboardingService(workspace).confirm(stage)
    except ValueError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"Confirmed: {stage.value}")
    typer.echo(f"Next stage: {state.current_stage.value}")
    typer.echo(f"Onboarding complete: {str(state.is_complete).lower()}")


@notification_app.command("status")
def notification_status_command(
    workspace: WorkspaceOption = None,
    json_output: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show provider readiness without exposing credentials or webhook URLs."""
    from agent_job_radar.infrastructure.workspace import require_workspace

    paths = require_workspace(workspace)
    config = load_notification_config(paths.root)
    service = NotificationService(config)
    channels = service.status()
    payload = {
        "enabled": config.enabled,
        "send_on_dry_run": config.send_on_dry_run,
        "channels": channels,
    }
    if json_output:
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    typer.echo(f"Enabled: {str(config.enabled).lower()}")
    typer.echo(f"Send on dry-run: {str(config.send_on_dry_run).lower()}")
    if not channels:
        typer.echo("Channels: none")
    for channel in channels:
        typer.echo(
            f"{channel['channel_id']}\t{channel['provider']}\t"
            f"{'ready' if channel['ready'] else channel['detail']}"
        )


@notification_app.command("test")
def notification_test_command(workspace: WorkspaceOption = None) -> None:
    """Send a test message after the user explicitly requests this external action."""
    from agent_job_radar.infrastructure.workspace import require_workspace

    paths = require_workspace(workspace)
    config = load_notification_config(paths.root)
    if not config.enabled:
        typer.echo("ERROR: Notifications are disabled", err=True)
        raise typer.Exit(2)
    control = ControlService(paths.root)
    try:
        goal = control.current_goal()
        evaluation = PolicyEngine(load_app_config(paths.root).policy).evaluate(
            RiskLevel.SEND_NOTIFICATION, goal.autonomy_level
        )
        if evaluation.result.value != "allow":
            typer.echo(
                f"ERROR: Notification policy result is {evaluation.result.value}",
                err=True,
            )
            raise typer.Exit(2)
        service = NotificationService(config)
        timestamp = datetime.now().astimezone().isoformat()
        message = NotificationMessage(
            run_id="notification-test",
            subject=f"{config.subject_prefix} 通知测试",
            text_body=f"Agent Job Radar 通知链路测试。\n\n时间: {timestamp}",
            html_body=None,
            report_path="",
        )
        results = asyncio.run(service.send(message))
        if not results:
            typer.echo("ERROR: No enabled notification channels", err=True)
            raise typer.Exit(2)
        failed = False
        for result in results:
            control.repository.append_audit(
                "notification.test",
                {
                    "channel_id": result.channel_id,
                    "provider": result.provider,
                    "success": result.success,
                    "error_code": result.error_code,
                },
            )
            typer.echo(
                f"{result.channel_id}\t{result.provider}\t"
                f"{'sent' if result.success else result.error_code}"
            )
            failed = failed or not result.success
        if failed:
            raise typer.Exit(1)
    finally:
        control.close()


@app.command("open")
def open_command(workspace: WorkspaceOption = None) -> None:
    """Open the latest local report until the dynamic dashboard is implemented."""
    from agent_job_radar.infrastructure.workspace import require_workspace

    paths = require_workspace(workspace)
    reports = sorted(
        (paths.root / "reports").glob("run-*.md"),
        key=lambda item: item.stat().st_mtime,
    )
    if not reports:
        typer.echo("No report yet. Run: agent-job-radar start --dry-run")
        raise typer.Exit(1)
    latest = reports[-1]
    opened = webbrowser.open(latest.as_uri())
    typer.echo(f"Latest local report: {latest}")
    if not opened:
        typer.echo("The system browser did not accept the request; open the path manually.")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
