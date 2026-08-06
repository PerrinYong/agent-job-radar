from dataclasses import dataclass

from agent_job_radar.agents.tools import RiskLevel
from agent_job_radar.config.models import PolicyConfig
from agent_job_radar.domain.common import AutonomyLevel
from agent_job_radar.domain.run import PolicyResult


@dataclass(frozen=True)
class PolicyEvaluation:
    result: PolicyResult
    reason: str
    policy_version: str


class PolicyEngine:
    def __init__(self, config: PolicyConfig) -> None:
        self.config = config

    def evaluate(
        self, risk: RiskLevel, autonomy: AutonomyLevel, *, has_required_scope: bool = False
    ) -> PolicyEvaluation:
        version = self.config.version
        if risk in {RiskLevel.SUBMIT_APPLICATION, RiskLevel.MODIFY_SECURITY_POLICY}:
            return PolicyEvaluation(PolicyResult.DENY, "Operation is prohibited", version)
        if risk is RiskLevel.READ_PUBLIC:
            if autonomy < AutonomyLevel.READ_ONLY:
                return PolicyEvaluation(PolicyResult.DENY, "Goal is explain-only", version)
            return PolicyEvaluation(PolicyResult.ALLOW, "Public read is allowed", version)
        if risk is RiskLevel.READ_PRIVATE_MINIMAL:
            result = PolicyResult.ALLOW if has_required_scope else PolicyResult.DENY
            return PolicyEvaluation(result, "Private data requires an explicit scope", version)
        if risk is RiskLevel.LOCAL_STATE_WRITE:
            if autonomy < AutonomyLevel.LOCAL_WRITE:
                return PolicyEvaluation(PolicyResult.DENY, "Goal cannot write local state", version)
            return PolicyEvaluation(PolicyResult.ALLOW, "Policy-checked local write", version)
        if risk is RiskLevel.SEND_NOTIFICATION:
            if autonomy < AutonomyLevel.LOCAL_WRITE:
                return PolicyEvaluation(
                    PolicyResult.DENY, "Goal cannot send notifications", version
                )
            return PolicyEvaluation(PolicyResult.ALLOW, "Notification allowed by policy", version)
        return PolicyEvaluation(PolicyResult.ASK, "Explicit human approval is required", version)
