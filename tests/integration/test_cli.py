import json
from pathlib import Path

from typer.testing import CliRunner

from agent_job_radar.interfaces.cli.app import app

runner = CliRunner()


def test_milestone_zero_acceptance_commands(tmp_path: Path) -> None:
    workspace = tmp_path / "private"

    initialized = runner.invoke(app, ["init", "--workspace", str(workspace)])
    workspace_status = runner.invoke(
        app, ["workspace", "status", "--json", "--workspace", str(workspace)]
    )
    onboarding = runner.invoke(
        app, ["onboarding", "status", "--json", "--workspace", str(workspace)]
    )
    notifications = runner.invoke(
        app, ["notification", "status", "--json", "--workspace", str(workspace)]
    )
    notification_test = runner.invoke(
        app, ["notification", "test", "--workspace", str(workspace)]
    )
    scheduled = runner.invoke(
        app,
        [
            "run",
            "once",
            "--trigger",
            "schedule",
            "--dry-run",
            "--workspace",
            str(workspace),
        ],
    )
    started = runner.invoke(app, ["start", "--dry-run", "--workspace", str(workspace)])
    status = runner.invoke(app, ["agent", "status", "--workspace", str(workspace)])
    doctor = runner.invoke(app, ["doctor", "--workspace", str(workspace)])

    assert initialized.exit_code == 0, initialized.output
    assert workspace_status.exit_code == 0, workspace_status.output
    assert json.loads(workspace_status.output)["onboarding_stage"] == "privacy"
    assert onboarding.exit_code == 0, onboarding.output
    assert json.loads(onboarding.output)["completed_stages"] == []
    assert notifications.exit_code == 0, notifications.output
    assert json.loads(notifications.output) == {
        "enabled": False,
        "send_on_dry_run": False,
        "channels": [],
    }
    assert notification_test.exit_code == 2
    assert "Notifications are disabled" in notification_test.output
    assert scheduled.exit_code == 0, scheduled.output
    assert started.exit_code == 0, started.output
    assert "completed" in started.output
    assert status.exit_code == 0, status.output
    assert "Pending approvals: 0" in status.output
    assert doctor.exit_code == 0, doctor.output
    assert "PASS database" in doctor.output
    assert "PASS private-profile-layout" in doctor.output
    assert "PASS private-profile-schema" in doctor.output


def test_conversation_stage_requires_explicit_order(tmp_path: Path) -> None:
    workspace = tmp_path / "private"
    runner.invoke(app, ["init", "--workspace", str(workspace)])

    out_of_order = runner.invoke(
        app, ["onboarding", "confirm", "profile", "--workspace", str(workspace)]
    )
    confirmed = runner.invoke(
        app, ["onboarding", "confirm", "privacy", "--workspace", str(workspace)]
    )

    assert out_of_order.exit_code == 2
    assert "current stage is privacy" in out_of_order.output
    assert confirmed.exit_code == 0, confirmed.output
    assert "Next stage: profile" in confirmed.output
