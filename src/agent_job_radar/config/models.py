from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class TargetConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_families: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)


class ConstraintConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hard: list[str] = Field(default_factory=list)
    soft: list[str] = Field(default_factory=list)
    unknown: list[str] = Field(default_factory=list)


class SourceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: list[str] = Field(default_factory=lambda: ["manual-url", "manual-content"])
    allow_domains: list[str] = Field(default_factory=list)


class PolicyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str = "1"
    read_public: str = "allow"
    read_private_minimal: str = "allow_by_scope"
    local_state_write: str = "policy_checked"
    browser_authenticated: str = "ask"
    send_notification: str = "allow_by_policy"
    send_email: str = "always_ask"
    submit_application: str = "deny"
    modify_security_policy: str = "deny"


class AppConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1"
    targets: TargetConfig = Field(default_factory=TargetConfig)
    constraints: ConstraintConfig = Field(default_factory=ConstraintConfig)
    sources: SourceConfig = Field(default_factory=SourceConfig)
    policy: PolicyConfig = Field(default_factory=PolicyConfig)


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    return value if isinstance(value, dict) else {}


def load_app_config(workspace: Path) -> AppConfig:
    config_dir = workspace / "config"
    return AppConfig(
        targets=TargetConfig.model_validate(_read_yaml(config_dir / "targets.yaml")),
        constraints=ConstraintConfig.model_validate(_read_yaml(config_dir / "constraints.yaml")),
        sources=SourceConfig.model_validate(_read_yaml(config_dir / "sources.yaml")),
        policy=PolicyConfig.model_validate(_read_yaml(config_dir / "policy.yaml")),
    )

