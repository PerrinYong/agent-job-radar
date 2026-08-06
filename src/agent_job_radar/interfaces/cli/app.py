import asyncio
import json
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

from agent_job_radar import __version__
from agent_job_radar.application.control import ControlService
from agent_job_radar.application.conversation import OnboardingService, get_workspace_summary
from agent_job_radar.application.doctor import run_doctor
from agent_job_radar.application.notification import build_report_notification
from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.config.notifications import load_notification_config
from agent_job_radar.domain.common import new_id
from agent_job_radar.domain.goal import GoalStatus
from agent_job_radar.domain.onboarding import OnboardingStage
from agent_job_radar.infrastructure.db.repository import StateRepository
from agent_job_radar.infrastructure.notifications.base import NotificationMessage
from agent_job_radar.infrastructure.notifications.service import NotificationService
from agent_job_radar.infrastructure.workspace import (
    UnsafeWorkspaceError,
    WorkspacePaths,
    require_workspace,
)

app = typer.Typer(
    name="agent-job-radar",
    help="Optional deterministic tools for a Codex-driven job radar project.",
    no_args_is_help=True,
)
goal_app = typer.Typer(help="Inspect or change the persisted human Goal state.")
workspace_app = typer.Typer(help="Inspect sanitized private-workspace state for an Agent.")
onboarding_app = typer.Typer(help="Persist explicit onboarding confirmations.")
notification_app = typer.Typer(help="Inspect or use configured report notifications.")
app.add_typer(goal_app, name="goal")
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
    """The Codex session is the Agent; this CLI is only an optional tool surface."""


@app.command("init")
def init_command(workspace: WorkspaceOption = None) -> None:
    """Create the external private workspace without starting an Agent."""
    try:
        paths, goal = initialize_application(workspace)
    except UnsafeWorkspaceError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo("档案已创建")
    typer.echo(f"目标已创建: {goal.goal_id}")
    typer.echo(f"私有工作区: {paths.root}")
    typer.echo("下一步: 在以本仓库为根目录的 Codex 项目中新建会话并直接发送目标")


@goal_app.command("status")
def goal_status_command(workspace: WorkspaceOption = None) -> None:
    """Show the persisted Goal; this does not start or invoke an Agent."""
    service = ControlService(workspace)
    try:
        goal = service.current_goal()
        typer.echo(f"Goal: {goal.goal_id}")
        typer.echo(f"Status: {goal.status.value}")
        typer.echo(f"Objective: {goal.objective}")
    finally:
        service.close()


@goal_app.command("pause")
def goal_pause_command(workspace: WorkspaceOption = None) -> None:
    service = ControlService(workspace)
    try:
        goal = service.set_goal_status(GoalStatus.PAUSED)
        typer.echo(f"Goal paused: {goal.goal_id}")
    finally:
        service.close()


@goal_app.command("resume")
def goal_resume_command(workspace: WorkspaceOption = None) -> None:
    service = ControlService(workspace)
    try:
        goal = service.set_goal_status(GoalStatus.ACTIVE)
        typer.echo(f"Goal resumed: {goal.goal_id}")
    finally:
        service.close()


@app.command("doctor")
def doctor_command(workspace: WorkspaceOption = None) -> None:
    """Validate privacy boundaries, configuration, and local state."""
    results = run_doctor(workspace)
    for result in results:
        typer.echo(f"{'PASS' if result.passed else 'FAIL'} {result.name}: {result.detail}")
    if not all(result.passed for result in results):
        raise typer.Exit(1)


@workspace_app.command("status")
def workspace_status_command(
    workspace: WorkspaceOption = None,
    json_output: Annotated[
        bool, typer.Option("--json", help="Emit sanitized structured output for the Agent."),
    ] = False,
) -> None:
    """Show control state without returning private profile values."""
    summary = get_workspace_summary(workspace)
    if json_output:
        typer.echo(summary.model_dump_json(indent=2))
        return
    typer.echo(f"Suggested onboarding stage: {summary.suggested_stage.value}")
    typer.echo(
        "Pending stages: "
        + (", ".join(stage.value for stage in summary.pending_stages) or "none")
    )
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
    """Show confirmed and pending onboarding areas."""
    state = OnboardingService(workspace).load()
    if json_output:
        payload = {
            **state.model_dump(mode="json"),
            "suggested_stage": state.suggested_stage.value,
            "pending_stages": [stage.value for stage in state.pending_stages],
        }
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    typer.echo(f"Suggested stage: {state.suggested_stage.value}")
    typer.echo(
        "Confirmed: "
        + (", ".join(stage.value for stage in state.completed_stages) or "none")
    )
    typer.echo(f"Complete: {str(state.is_complete).lower()}")


@onboarding_app.command("confirm")
def onboarding_confirm_command(
    stage: Annotated[OnboardingStage, typer.Argument(help="Area explicitly confirmed by user.")],
    workspace: WorkspaceOption = None,
) -> None:
    """Record explicit confirmation without imposing an Agent workflow."""
    try:
        state = OnboardingService(workspace).confirm(stage)
    except ValueError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"Confirmed: {stage.value}")
    typer.echo(f"Suggested next stage: {state.suggested_stage.value}")
    typer.echo(f"Onboarding complete: {str(state.is_complete).lower()}")


@notification_app.command("status")
def notification_status_command(
    workspace: WorkspaceOption = None,
    json_output: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show provider readiness without exposing secrets or webhook URLs."""
    paths = require_workspace(workspace)
    config = load_notification_config(paths.root)
    channels = NotificationService(config).status()
    payload = {
        "enabled": config.enabled,
        "channels": channels,
    }
    if json_output:
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    typer.echo(f"Enabled: {str(config.enabled).lower()}")
    if not channels:
        typer.echo("Channels: none")
    for channel in channels:
        typer.echo(
            f"{channel['channel_id']}\t{channel['provider']}\t"
            f"{'ready' if channel['ready'] else channel['detail']}"
        )


@notification_app.command("test")
def notification_test_command(workspace: WorkspaceOption = None) -> None:
    """Send a test message only after the user explicitly requests it."""
    paths = require_workspace(workspace)
    config = load_notification_config(paths.root)
    if not config.enabled:
        typer.echo("ERROR: Notifications are disabled", err=True)
        raise typer.Exit(2)
    timestamp = datetime.now().astimezone().isoformat()
    message = NotificationMessage(
        message_id=new_id("notification_test"),
        subject=f"{config.subject_prefix} 通知测试",
        text_body=f"Agent Job Radar 通知链路测试。\n\n时间: {timestamp}",
        html_body=None,
        report_path="",
    )
    _send_and_audit(paths, message, "notification.test")


@notification_app.command("send-report")
def notification_send_report_command(
    report: Annotated[Path, typer.Argument(help="Markdown report inside private reports/")],
    workspace: WorkspaceOption = None,
) -> None:
    """Send an Agent-authored report without creating or invoking an Agent."""
    paths = require_workspace(workspace)
    reports = (paths.root / "reports").resolve()
    candidate = report if report.is_absolute() else reports / report
    resolved = candidate.expanduser().resolve()
    try:
        resolved.relative_to(reports)
    except ValueError as exc:
        typer.echo("ERROR: Report must be inside the private reports directory", err=True)
        raise typer.Exit(2) from exc
    if not resolved.is_file():
        typer.echo(f"ERROR: Report not found: {resolved}", err=True)
        raise typer.Exit(2)
    config = load_notification_config(paths.root)
    if not config.enabled:
        typer.echo("ERROR: Notifications are disabled", err=True)
        raise typer.Exit(2)
    _send_and_audit(
        paths,
        build_report_notification(config, resolved),
        "notification.report",
    )


def _send_and_audit(
    paths: WorkspacePaths,
    message: NotificationMessage,
    event_type: str,
) -> None:
    config = load_notification_config(paths.root)
    results = asyncio.run(NotificationService(config).send(message))
    if not results:
        typer.echo("ERROR: No enabled notification channels", err=True)
        raise typer.Exit(2)
    repository = StateRepository(paths.database)
    try:
        repository.initialize()
        for result in results:
            repository.append_audit(
                event_type,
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
    finally:
        repository.close()
    if any(not result.success for result in results):
        raise typer.Exit(1)


@app.command("open")
def open_command(workspace: WorkspaceOption = None) -> None:
    """Open the newest Agent-authored local report."""
    paths = require_workspace(workspace)
    reports = sorted(
        (paths.root / "reports").glob("*.md"),
        key=lambda item: item.stat().st_mtime,
    )
    if not reports:
        typer.echo("No report yet. Ask the Agent to create one in private reports/.")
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
