import sys
from dataclasses import dataclass
from pathlib import Path

from agent_job_radar.config.models import load_app_config
from agent_job_radar.config.notifications import load_notification_config
from agent_job_radar.config.private_profile import load_private_profile
from agent_job_radar.infrastructure.db.repository import CURRENT_SCHEMA_REVISION, StateRepository
from agent_job_radar.infrastructure.workspace import (
    DIRECTORIES,
    PRIVATE_PROFILE_FILES,
    UnsafeWorkspaceError,
    require_workspace,
    validate_workspace_location,
)


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str


def run_doctor(workspace: Path | None = None) -> list[CheckResult]:
    results = [
        CheckResult(
            "python",
            sys.version_info >= (3, 12),
            f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        )
    ]
    try:
        paths = require_workspace(workspace)
        results.append(CheckResult("workspace", True, str(paths.root)))
    except (FileNotFoundError, UnsafeWorkspaceError) as exc:
        results.append(CheckResult("workspace", False, str(exc)))
        return results

    try:
        validate_workspace_location(paths.root)
        results.append(CheckResult("privacy-boundary", True, "Workspace is outside Git"))
    except UnsafeWorkspaceError as exc:
        results.append(CheckResult("privacy-boundary", False, str(exc)))

    missing = [name for name in DIRECTORIES if not (paths.root / name).is_dir()]
    results.append(
        CheckResult(
            "workspace-layout",
            not missing,
            "All directories exist" if not missing else str(missing),
        )
    )
    try:
        load_app_config(paths.root)
        results.append(CheckResult("configuration", True, "Schemas validated"))
    except Exception as exc:
        results.append(CheckResult("configuration", False, type(exc).__name__))
    try:
        load_notification_config(paths.root)
        results.append(CheckResult("notification-configuration", True, "Schema validated"))
    except Exception as exc:
        results.append(
            CheckResult("notification-configuration", False, type(exc).__name__)
        )

    missing_profile_files = [
        name for name in PRIVATE_PROFILE_FILES if not (paths.root / name).is_file()
    ]
    results.append(
        CheckResult(
            "private-profile-layout",
            not missing_profile_files,
            "All private profile files exist"
            if not missing_profile_files
            else f"Run init to create: {missing_profile_files}",
        )
    )
    try:
        load_private_profile(paths.root)
        results.append(CheckResult("private-profile-schema", True, "Schemas validated"))
    except Exception as exc:
        results.append(CheckResult("private-profile-schema", False, type(exc).__name__))

    repository = StateRepository(paths.database)
    try:
        repository.initialize()
        passed, detail = repository.health_check()
        results.append(CheckResult("database", passed, detail))
        revision = repository.schema_revision()
        results.append(
            CheckResult(
                "database-revision",
                revision == CURRENT_SCHEMA_REVISION,
                revision or "missing",
            )
        )
    finally:
        repository.close()
    return results
