"""Framework-independent domain models used by optional deterministic tools."""

from agent_job_radar.domain.goal import AgentGoal
from agent_job_radar.domain.onboarding import OnboardingStage, OnboardingState
from agent_job_radar.domain.profile import (
    CandidateProfile,
    PersonalityProfile,
    PrivateProfileBundle,
    PursuitsProfile,
)

__all__ = [
    "AgentGoal",
    "CandidateProfile",
    "OnboardingStage",
    "OnboardingState",
    "PersonalityProfile",
    "PrivateProfileBundle",
    "PursuitsProfile",
]
