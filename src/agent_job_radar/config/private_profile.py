from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from agent_job_radar.domain.profile import (
    CandidateProfile,
    EvidenceProfile,
    PersonalityProfile,
    PortfolioProfile,
    PrivateProfileBundle,
    PursuitsProfile,
)


def _load_yaml[ProfileModel: BaseModel](
    path: Path, model: type[ProfileModel]
) -> ProfileModel:
    if not path.exists():
        return model()
    raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    return model.model_validate(raw or {})


def load_private_profile(workspace: Path) -> PrivateProfileBundle:
    profile = workspace / "profile"
    return PrivateProfileBundle(
        candidate=_load_yaml(profile / "candidate.yaml", CandidateProfile),
        personality=_load_yaml(profile / "personality.yaml", PersonalityProfile),
        pursuits=_load_yaml(profile / "pursuits.yaml", PursuitsProfile),
        evidence=_load_yaml(profile / "evidence.yaml", EvidenceProfile),
        portfolio=_load_yaml(profile / "portfolio.yaml", PortfolioProfile),
    )
