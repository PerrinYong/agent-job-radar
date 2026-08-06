from pathlib import Path

from typer.testing import CliRunner

from agent_job_radar.interfaces.cli.app import app

runner = CliRunner()


def test_milestone_zero_acceptance_commands(tmp_path: Path) -> None:
    workspace = tmp_path / "private"

    initialized = runner.invoke(app, ["init", "--workspace", str(workspace)])
    started = runner.invoke(app, ["start", "--dry-run", "--workspace", str(workspace)])
    status = runner.invoke(app, ["agent", "status", "--workspace", str(workspace)])
    doctor = runner.invoke(app, ["doctor", "--workspace", str(workspace)])

    assert initialized.exit_code == 0, initialized.output
    assert started.exit_code == 0, started.output
    assert "completed" in started.output
    assert status.exit_code == 0, status.output
    assert "Pending approvals: 0" in status.output
    assert doctor.exit_code == 0, doctor.output
    assert "PASS database" in doctor.output

