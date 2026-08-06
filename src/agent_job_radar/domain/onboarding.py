from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class OnboardingStage(StrEnum):
    PRIVACY = "privacy"
    PROFILE = "profile"
    TARGETS = "targets"
    CONSTRAINTS = "constraints"
    SOURCES = "sources"
    POLICY = "policy"
    REVIEW = "review"


ONBOARDING_ORDER = tuple(OnboardingStage)
FLEXIBLE_STAGES = (
    OnboardingStage.PROFILE,
    OnboardingStage.TARGETS,
    OnboardingStage.CONSTRAINTS,
    OnboardingStage.SOURCES,
    OnboardingStage.POLICY,
)


class OnboardingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "2"
    completed_stages: list[OnboardingStage] = Field(default_factory=list)
    confirmations: dict[str, datetime] = Field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        return all(stage in self.completed_stages for stage in ONBOARDING_ORDER)

    @property
    def pending_stages(self) -> list[OnboardingStage]:
        return [stage for stage in ONBOARDING_ORDER if stage not in self.completed_stages]

    @property
    def suggested_stage(self) -> OnboardingStage:
        if OnboardingStage.PRIVACY not in self.completed_stages:
            return OnboardingStage.PRIVACY
        for stage in FLEXIBLE_STAGES:
            if stage not in self.completed_stages:
                return stage
        return OnboardingStage.REVIEW
