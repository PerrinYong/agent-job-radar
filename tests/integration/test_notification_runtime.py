import asyncio
from pathlib import Path

import httpx
import yaml

from agent_job_radar.agents.local_runtime import LocalDurableRuntime
from agent_job_radar.agents.runtime import AgentRunRequest, AgentRunResult
from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.config.notifications import NotificationConfig
from agent_job_radar.infrastructure.db.repository import StateRepository
from agent_job_radar.infrastructure.notifications.service import NotificationService


def test_report_is_persisted_then_delivered_and_audited(tmp_path: Path) -> None:
    paths, goal = initialize_application(tmp_path / "private")
    config = NotificationConfig.model_validate(
        {
            "enabled": True,
            "channels": [
                {
                    "id": "feishu-test",
                    "type": "feishu",
                    "webhook_url_env": "SYNTHETIC_FEISHU_URL",
                }
            ],
        }
    )
    (paths.root / "config" / "notifications.yaml").write_text(
        yaml.safe_dump(config.model_dump(mode="json"), allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://open.feishu.cn/open-apis/bot/v2/hook/synthetic"
        return httpx.Response(200, json={"code": 0})

    repository = StateRepository(paths.database)
    repository.initialize()

    async def execute() -> AgentRunResult:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            notifications = NotificationService(
                config,
                {
                    "SYNTHETIC_FEISHU_URL": (
                        "https://open.feishu.cn/open-apis/bot/v2/hook/synthetic"
                    )
                },
                client,
            )
            runtime = LocalDurableRuntime(repository, paths.root, notifications)
            return await runtime.run(AgentRunRequest(goal_id=goal.goal_id))

    result = asyncio.run(execute())
    checkpoint = repository.latest_checkpoint(result.run.run_id)

    assert result.report_path is not None
    assert Path(result.report_path).exists()
    assert checkpoint is not None
    notification = checkpoint.state["notification"]
    assert isinstance(notification, dict)
    assert notification["status"] == "delivered"
    repository.close()
