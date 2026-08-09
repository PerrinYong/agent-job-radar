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
    status = runner.invoke(app, ["goal", "status", "--workspace", str(workspace)])
    doctor = runner.invoke(app, ["doctor", "--workspace", str(workspace)])

    assert initialized.exit_code == 0, initialized.output
    assert workspace_status.exit_code == 0, workspace_status.output
    assert json.loads(workspace_status.output)["suggested_stage"] == "privacy"
    assert onboarding.exit_code == 0, onboarding.output
    assert json.loads(onboarding.output)["completed_stages"] == []
    assert notifications.exit_code == 0, notifications.output
    assert json.loads(notifications.output) == {
        "enabled": False,
        "channels": [],
    }
    assert notification_test.exit_code == 2
    assert "Notifications are disabled" in notification_test.output
    assert status.exit_code == 0, status.output
    assert "Objective:" in status.output
    assert doctor.exit_code == 0, doctor.output
    assert "PASS goal-state" in doctor.output
    assert "PASS private-profile-layout" in doctor.output
    assert "PASS private-profile-schema" in doctor.output


def test_privacy_must_be_confirmed_before_personal_onboarding(tmp_path: Path) -> None:
    workspace = tmp_path / "private"
    runner.invoke(app, ["init", "--workspace", str(workspace)])

    out_of_order = runner.invoke(
        app, ["onboarding", "confirm", "profile", "--workspace", str(workspace)]
    )
    confirmed = runner.invoke(
        app, ["onboarding", "confirm", "privacy", "--workspace", str(workspace)]
    )

    assert out_of_order.exit_code == 2
    assert "Privacy must be confirmed" in out_of_order.output
    assert confirmed.exit_code == 0, confirmed.output
    assert "Suggested next stage: profile" in confirmed.output


def test_send_report_rejects_files_outside_private_reports(tmp_path: Path) -> None:
    workspace = tmp_path / "private"
    outside = tmp_path / "synthetic.md"
    outside.write_text("# Synthetic\n", encoding="utf-8")
    runner.invoke(app, ["init", "--workspace", str(workspace)])

    result = runner.invoke(
        app,
        [
            "notification",
            "send-report",
            str(outside),
            "--workspace",
            str(workspace),
        ],
    )

    assert result.exit_code == 2
    assert "inside the private reports directory" in result.output
