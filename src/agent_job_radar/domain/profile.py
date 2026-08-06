from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IdentityProfile(StrictModel):
    display_name: str | None = None
    location: str | None = None
    languages: list[str] = Field(default_factory=list)


class CapabilityProfile(StrictModel):
    skills: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)


class ExperienceProfile(StrictModel):
    roles: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    achievements: list[dict[str, Any]] = Field(default_factory=list)


class PreferenceProfile(StrictModel):
    targets: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    company_stages: list[str] = Field(default_factory=list)


class PersonalConstraintProfile(StrictModel):
    hard: list[str] = Field(default_factory=list)
    soft: list[str] = Field(default_factory=list)
    unknown: list[str] = Field(default_factory=list)


class CandidateEvidenceProfile(StrictModel):
    source_documents: list[str] = Field(default_factory=list)
    verified_claims: list[str] = Field(default_factory=list)


class CandidateProfile(StrictModel):
    schema_version: str = "1"
    identity: IdentityProfile = Field(default_factory=IdentityProfile)
    capabilities: CapabilityProfile = Field(default_factory=CapabilityProfile)
    experience: ExperienceProfile = Field(default_factory=ExperienceProfile)
    preferences: PreferenceProfile = Field(default_factory=PreferenceProfile)
    constraints: PersonalConstraintProfile = Field(default_factory=PersonalConstraintProfile)
    evidence: CandidateEvidenceProfile = Field(default_factory=CandidateEvidenceProfile)


class WorkingStyle(StrictModel):
    preferred_environment: list[str] = Field(default_factory=list)
    collaboration: list[str] = Field(default_factory=list)
    decision_style: list[str] = Field(default_factory=list)
    communication: list[str] = Field(default_factory=list)


class PersonalityProfile(StrictModel):
    schema_version: str = "1"
    self_description: list[str] = Field(default_factory=list)
    working_style: WorkingStyle = Field(default_factory=WorkingStyle)
    strengths: list[str] = Field(default_factory=list)
    growth_areas: list[str] = Field(default_factory=list)
    energizers: list[str] = Field(default_factory=list)
    drainers: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)


class PursuitsProfile(StrictModel):
    schema_version: str = "1"
    long_term_direction: list[str] = Field(default_factory=list)
    desired_impact: list[str] = Field(default_factory=list)
    preferred_problems: list[str] = Field(default_factory=list)
    learning_goals: list[str] = Field(default_factory=list)
    lifestyle_goals: list[str] = Field(default_factory=list)
    success_definition: list[str] = Field(default_factory=list)
    non_negotiables: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)


class EvidenceSource(StrictModel):
    evidence_id: str
    kind: str
    path_or_url: str
    note: str | None = None
    confirmed: bool = False


class EvidenceProfile(StrictModel):
    schema_version: str = "1"
    sources: list[EvidenceSource] = Field(default_factory=list)


class PortfolioItem(StrictModel):
    title: str
    summary: str
    url: HttpUrl | None = None
    evidence_refs: list[str] = Field(default_factory=list)


class PortfolioProfile(StrictModel):
    schema_version: str = "1"
    items: list[PortfolioItem] = Field(default_factory=list)


class PrivateProfileBundle(StrictModel):
    candidate: CandidateProfile = Field(default_factory=CandidateProfile)
    personality: PersonalityProfile = Field(default_factory=PersonalityProfile)
    pursuits: PursuitsProfile = Field(default_factory=PursuitsProfile)
    evidence: EvidenceProfile = Field(default_factory=EvidenceProfile)
    portfolio: PortfolioProfile = Field(default_factory=PortfolioProfile)

