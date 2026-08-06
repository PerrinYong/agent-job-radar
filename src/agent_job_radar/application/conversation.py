from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from agent_job_radar.config.models import load_app_config
from agent_job_radar.config.notifications import load_notification_config
from agent_job_radar.config.private_profile import load_private_profile
from agent_job_radar.domain.common import utc_now
from agent_job_radar.domain.onboarding import (
    ONBOARDING_ORDER,
    OnboardingStage,
    OnboardingState,
)
from agent_job_radar.infrastructure.db.repository import StateRepository
from agent_job_radar.infrastructure.workspace import WorkspacePaths, require_workspace


class WorkspaceSummary(BaseModel):
    """Sanitized state for an external conversational Agent."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1"
    workspace: str
    onboarding_stage: OnboardingStage
    onboarding_complete: bool
    completed_stages: list[OnboardingStage]
    profile_fact_counts: dict[str, int] = Field(default_factory=dict)
    target_counts: dict[str, int] = Field(default_factory=dict)
    constraint_counts: dict[str, int] = Field(default_factory=dict)
    enabled_source_count: int
    notifications_enabled: bool
    notification_channel_count: int
    policy_version: str
    goal_id: str | None
    goal_status: str | None
    latest_run_id: str | None
    latest_run_status: str | None
    next_action: str


class OnboardingService:
    def __init__(self, workspace: Path | None = None) -> None:
        self.paths = require_workspace(workspace)

    @property
    def state_path(self) -> Path:
        return self.paths.root / "state" / "onboarding.yaml"

    def load(self) -> OnboardingState:
        if not self.state_path.exists():
            state = OnboardingState()
            self.save(state)
            return state
        raw = yaml.safe_load(self.state_path.read_text(encoding="utf-8"))
        return OnboardingState.model_validate(raw or {})

    def save(self, state: OnboardingState) -> None:
        temporary = self.state_path.with_suffix(".yaml.tmp")
        temporary.write_text(
            yaml.safe_dump(
                state.model_dump(mode="json"), allow_unicode=True, sort_keys=False
            ),
            encoding="utf-8",
        )
        temporary.replace(self.state_path)

    def confirm(self, stage: OnboardingStage) -> OnboardingState:
        state = self.load()
        if stage in state.completed_stages:
            return state
        if stage is not state.current_stage:
            raise ValueError(
                f"Cannot confirm {stage.value}; current stage is {state.current_stage.value}"
            )
        self._validate_stage(stage)
        state.completed_stages.append(stage)
        state.confirmations[stage.value] = utc_now()
        state.current_stage = state.next_stage_after(stage)
        self.save(state)
        return state

    def _validate_stage(self, stage: OnboardingStage) -> None:
        if stage is OnboardingStage.PROFILE:
            counts = _candidate_fact_counts(self.paths.root)
            if sum(counts.values()) == 0:
                raise ValueError("Profile has no confirmed capabilities or experience")
        elif stage is OnboardingStage.TARGETS:
            if not load_app_config(self.paths.root).targets.role_families:
                raise ValueError("At least one target role family is required")
        elif stage is OnboardingStage.SOURCES:
            if not load_app_config(self.paths.root).sources.enabled:
                raise ValueError("At least one source must be enabled")
        elif stage is OnboardingStage.REVIEW:
            state = self.load()
            required = set(ONBOARDING_ORDER) - {OnboardingStage.REVIEW}
            if not required.issubset(state.completed_stages):
                raise ValueError("All previous onboarding stages must be confirmed")


def _read_yaml(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    return raw if isinstance(raw, dict) else {}


def _candidate_fact_counts(workspace: Path) -> dict[str, int]:
    candidate = _read_yaml(workspace / "profile" / "candidate.yaml")
    capabilities = candidate.get("capabilities", {})
    experience = candidate.get("experience", {})
    resume = workspace / "profile" / "resume.md"
    resume_text = resume.read_text(encoding="utf-8") if resume.exists() else ""
    return {
        "skills": len(capabilities.get("skills", [])),
        "domains": len(capabilities.get("domains", [])),
        "roles": len(experience.get("roles", [])),
        "projects": len(experience.get("projects", [])),
        "achievements": len(experience.get("achievements", [])),
        "resume_present": int(bool(resume_text.replace("# Private resume", "").strip())),
    }


def _personal_context_counts(workspace: Path) -> dict[str, int]:
    bundle = load_private_profile(workspace)
    working_style = bundle.personality.working_style
    personality_signals = sum(
        len(values)
        for values in (
            bundle.personality.self_description,
            working_style.preferred_environment,
            working_style.collaboration,
            working_style.decision_style,
            working_style.communication,
            bundle.personality.strengths,
            bundle.personality.growth_areas,
            bundle.personality.energizers,
            bundle.personality.drainers,
        )
    )
    pursuit_signals = sum(
        len(values)
        for values in (
            bundle.pursuits.long_term_direction,
            bundle.pursuits.desired_impact,
            bundle.pursuits.preferred_problems,
            bundle.pursuits.learning_goals,
            bundle.pursuits.lifestyle_goals,
            bundle.pursuits.success_definition,
            bundle.pursuits.non_negotiables,
        )
    )
    return {
        "personality_signals": personality_signals,
        "pursuit_signals": pursuit_signals,
        "evidence_sources": len(bundle.evidence.sources),
        "portfolio_items": len(bundle.portfolio.items),
    }


def get_workspace_summary(workspace: Path | None = None) -> WorkspaceSummary:
    paths: WorkspacePaths = require_workspace(workspace)
    onboarding = OnboardingService(paths.root).load()
    config = load_app_config(paths.root)
    notification_config = load_notification_config(paths.root)
    repository = StateRepository(paths.database)
    try:
        repository.initialize()
        goal = repository.get_current_goal()
        latest = repository.get_latest_run(goal.goal_id) if goal else None
    finally:
        repository.close()
    return WorkspaceSummary(
        workspace=str(paths.root),
        onboarding_stage=onboarding.current_stage,
        onboarding_complete=onboarding.is_complete,
        completed_stages=onboarding.completed_stages,
        profile_fact_counts={
            **_candidate_fact_counts(paths.root),
            **_personal_context_counts(paths.root),
        },
        target_counts={
            "role_families": len(config.targets.role_families),
            "locations": len(config.targets.locations),
            "industries": len(config.targets.industries),
        },
        constraint_counts={
            "hard": len(config.constraints.hard),
            "soft": len(config.constraints.soft),
            "unknown": len(config.constraints.unknown),
        },
        enabled_source_count=len(config.sources.enabled),
        notifications_enabled=notification_config.enabled,
        notification_channel_count=len(notification_config.channels),
        policy_version=config.policy.version,
        goal_id=goal.goal_id if goal else None,
        goal_status=goal.status.value if goal else None,
        latest_run_id=latest.run_id if latest else None,
        latest_run_status=latest.status.value if latest else None,
        next_action=(
            "run_doctor_and_start"
            if onboarding.is_complete
            else f"continue_onboarding:{onboarding.current_stage.value}"
        ),
    )
