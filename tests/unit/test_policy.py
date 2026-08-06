from agent_job_radar.agents.policies import PolicyEngine
from agent_job_radar.agents.tools import RiskLevel
from agent_job_radar.config.models import PolicyConfig
from agent_job_radar.domain.common import AutonomyLevel
from agent_job_radar.domain.run import PolicyResult


def test_application_submission_is_always_denied() -> None:
    evaluation = PolicyEngine(PolicyConfig()).evaluate(
        RiskLevel.SUBMIT_APPLICATION, AutonomyLevel.EXECUTE_EXTERNAL_ACTION
    )

    assert evaluation.result is PolicyResult.DENY


def test_email_requires_human_approval() -> None:
    evaluation = PolicyEngine(PolicyConfig()).evaluate(
        RiskLevel.SEND_EMAIL, AutonomyLevel.EXECUTE_EXTERNAL_ACTION
    )

    assert evaluation.result is PolicyResult.ASK

