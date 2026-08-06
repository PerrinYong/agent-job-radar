from datetime import datetime, timedelta
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from agent_job_radar.domain.common import new_id, utc_now


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: str = Field(default_factory=lambda: new_id("approval"))
    run_id: str
    tool_call_id: str
    tool_name: str
    risk_level: str
    arguments_redacted: dict[str, object] = Field(default_factory=dict)
    arguments_hash: str
    reason: str
    policy_version: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    expires_at: datetime = Field(default_factory=lambda: utc_now() + timedelta(hours=24))
    resume_checkpoint_id: str
    created_at: datetime = Field(default_factory=utc_now)

    def is_valid_for(self, *, arguments_hash: str, policy_version: str) -> bool:
        return (
            self.status is ApprovalStatus.APPROVED
            and self.arguments_hash == arguments_hash
            and self.policy_version == policy_version
            and self.expires_at > utc_now()
        )

