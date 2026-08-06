import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

WORKSPACE_ENV = "AGENT_JOB_RADAR_HOME"
DIRECTORIES = (
    "profile",
    "config",
    "state/migrations",
    "snapshots",
    "reports",
    "imports",
    "logs",
    "cache",
)
PRIVATE_PROFILE_FILES = (
    "profile/candidate.yaml",
    "profile/resume.md",
    "profile/personality.yaml",
    "profile/pursuits.yaml",
    "profile/evidence.yaml",
    "profile/portfolio.yaml",
)


class UnsafeWorkspaceError(ValueError):
    pass


@dataclass(frozen=True)
class WorkspacePaths:
    root: Path

    @property
    def database(self) -> Path:
        return self.root / "state" / "agent-job-radar.sqlite"

    @property
    def marker(self) -> Path:
        return self.root / ".agent-job-radar-workspace"


def default_workspace() -> Path:
    override = os.environ.get(WORKSPACE_ENV)
    if override:
        return Path(override).expanduser().resolve()
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return (base / "Agent Job Radar").resolve()
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return (data_home / "agent-job-radar").resolve()


def find_git_root(path: Path) -> Path | None:
    candidate = path.resolve()
    if not candidate.exists() or candidate.is_file():
        candidate = candidate.parent
    for parent in (candidate, *candidate.parents):
        if (parent / ".git").exists():
            return parent
    return None


def validate_workspace_location(path: Path) -> None:
    git_root = find_git_root(path)
    if git_root is not None:
        raise UnsafeWorkspaceError(
            f"Private workspace must be outside a Git repository (detected {git_root})."
        )


def _write_yaml(path: Path, value: dict[str, Any]) -> None:
    if path.exists():
        return
    path.write_text(
        yaml.safe_dump(value, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


def initialize_workspace(path: Path | None = None) -> WorkspacePaths:
    root = (path or default_workspace()).expanduser().resolve()
    validate_workspace_location(root)
    for relative in DIRECTORIES:
        (root / relative).mkdir(parents=True, exist_ok=True)
    paths = WorkspacePaths(root)
    if not paths.marker.exists():
        paths.marker.write_text("schema_version: 1\n", encoding="utf-8")

    _write_yaml(
        root / "profile" / "candidate.yaml",
        {
            "schema_version": "1",
            "identity": {"display_name": None, "location": None, "languages": []},
            "capabilities": {"skills": [], "domains": [], "platforms": [], "tools": []},
            "experience": {"roles": [], "projects": [], "achievements": []},
            "preferences": {"targets": [], "industries": [], "company_stages": []},
            "constraints": {"hard": [], "soft": [], "unknown": []},
            "evidence": {"source_documents": [], "verified_claims": []},
        },
    )
    _write_yaml(
        root / "profile" / "personality.yaml",
        {
            "schema_version": "1",
            "self_description": [],
            "working_style": {
                "preferred_environment": [],
                "collaboration": [],
                "decision_style": [],
                "communication": [],
            },
            "strengths": [],
            "growth_areas": [],
            "energizers": [],
            "drainers": [],
            "evidence_refs": [],
            "unknowns": [],
        },
    )
    _write_yaml(
        root / "profile" / "pursuits.yaml",
        {
            "schema_version": "1",
            "long_term_direction": [],
            "desired_impact": [],
            "preferred_problems": [],
            "learning_goals": [],
            "lifestyle_goals": [],
            "success_definition": [],
            "non_negotiables": [],
            "unknowns": [],
        },
    )
    _write_yaml(root / "profile" / "evidence.yaml", {"schema_version": "1", "sources": []})
    _write_yaml(root / "profile" / "portfolio.yaml", {"schema_version": "1", "items": []})
    resume = root / "profile" / "resume.md"
    if not resume.exists():
        resume.write_text("# Private resume\n\n", encoding="utf-8")
    defaults: dict[str, dict[str, Any]] = {
        "targets.yaml": {"role_families": [], "locations": [], "industries": []},
        "constraints.yaml": {"hard": [], "soft": [], "unknown": []},
        "sources.yaml": {
            "enabled": ["manual-url", "manual-content"],
            "allow_domains": [],
        },
        "policy.yaml": {
            "version": "1",
            "read_public": "allow",
            "read_private_minimal": "allow_by_scope",
            "local_state_write": "policy_checked",
            "browser_authenticated": "ask",
            "send_notification": "allow_by_policy",
            "send_email": "always_ask",
            "submit_application": "deny",
            "modify_security_policy": "deny",
        },
        "notifications.yaml": {
            "schema_version": "1",
            "enabled": False,
            "send_on_dry_run": False,
            "subject_prefix": "[Agent Job Radar]",
            "report_title": "求职雷达运行报告",
            "channels": [],
        },
        "scoring.yaml": {
            "fit_weights": {
                "direction": 25,
                "growth": 15,
                "authority": 15,
                "compensation": 15,
                "sustainability": 10,
                "company_quality": 10,
                "transition": 5,
                "completeness": 5,
            }
        },
    }
    for name, value in defaults.items():
        _write_yaml(root / "config" / name, value)
    return paths


def require_workspace(path: Path | None = None) -> WorkspacePaths:
    paths = WorkspacePaths((path or default_workspace()).expanduser().resolve())
    if not paths.marker.exists():
        raise FileNotFoundError(f"Workspace is not initialized: {paths.root}")
    validate_workspace_location(paths.root)
    return paths
