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


class OnboardingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1"
    current_stage: OnboardingStage = OnboardingStage.PRIVACY
    completed_stages: list[OnboardingStage] = Field(default_factory=list)
    confirmations: dict[str, datetime] = Field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        return all(stage in self.completed_stages for stage in ONBOARDING_ORDER)

    def next_stage_after(self, stage: OnboardingStage) -> OnboardingStage:
        index = ONBOARDING_ORDER.index(stage)
        return ONBOARDING_ORDER[min(index + 1, len(ONBOARDING_ORDER) - 1)]

