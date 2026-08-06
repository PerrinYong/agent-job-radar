from pathlib import Path

import pytest
import yaml

from agent_job_radar.application.conversation import OnboardingService, get_workspace_summary
from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.domain.onboarding import OnboardingStage


def _write_yaml(path: Path, value: object) -> None:
    path.write_text(yaml.safe_dump(value, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_onboarding_persists_only_explicit_confirmations(tmp_path: Path) -> None:
    paths, _goal = initialize_application(tmp_path / "private")
    service = OnboardingService(paths.root)

    assert service.load().suggested_stage is OnboardingStage.PRIVACY
    service.confirm(OnboardingStage.PRIVACY)

    service.confirm(OnboardingStage.CONSTRAINTS)

    with pytest.raises(ValueError, match="no confirmed capabilities"):
        service.confirm(OnboardingStage.PROFILE)

    candidate_path = paths.root / "profile" / "candidate.yaml"
    candidate = yaml.safe_load(candidate_path.read_text(encoding="utf-8"))
    candidate["capabilities"]["skills"] = ["Synthetic skill"]
    _write_yaml(candidate_path, candidate)
    service.confirm(OnboardingStage.PROFILE)

    targets_path = paths.root / "config" / "targets.yaml"
    targets = yaml.safe_load(targets_path.read_text(encoding="utf-8"))
    targets["role_families"] = ["Synthetic role"]
    _write_yaml(targets_path, targets)

    for stage in (
        OnboardingStage.POLICY,
        OnboardingStage.SOURCES,
        OnboardingStage.TARGETS,
        OnboardingStage.REVIEW,
    ):
        service.confirm(stage)

    state = service.load()
    summary = get_workspace_summary(paths.root)
    assert state.is_complete
    assert summary.onboarding_complete
    assert summary.next_action == "ready_for_agent_task"
    assert summary.profile_fact_counts["skills"] == 1


def test_legacy_sequential_onboarding_state_is_read_without_forcing_order(
    tmp_path: Path,
) -> None:
    paths, _goal = initialize_application(tmp_path / "private")
    state_path = paths.root / "state" / "onboarding.yaml"
    _write_yaml(
        state_path,
        {
            "schema_version": "1",
            "current_stage": "profile",
            "completed_stages": ["privacy"],
            "confirmations": {},
        },
    )

    state = OnboardingService(paths.root).load()

    assert state.schema_version == "2"
    assert state.suggested_stage is OnboardingStage.PROFILE
    assert OnboardingStage.CONSTRAINTS in state.pending_stages
