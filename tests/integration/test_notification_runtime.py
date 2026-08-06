import asyncio
from pathlib import Path

import httpx

from agent_job_radar.application.notification import build_report_notification
from agent_job_radar.application.onboarding import initialize_application
from agent_job_radar.config.notifications import NotificationConfig
from agent_job_radar.infrastructure.notifications.base import DeliveryResult
from agent_job_radar.infrastructure.notifications.service import NotificationService


def test_agent_authored_report_can_be_delivered_by_optional_tool(tmp_path: Path) -> None:
    paths, _goal = initialize_application(tmp_path / "private")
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
    report = paths.root / "reports" / "synthetic-report.md"
    report.write_text("# Synthetic report\n", encoding="utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://open.feishu.cn/open-apis/bot/v2/hook/synthetic"
        return httpx.Response(200, json={"code": 0})

    async def execute() -> list[DeliveryResult]:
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
            message = build_report_notification(
                config, report, message_id="message_synthetic"
            )
            return await notifications.send(message)

    deliveries = asyncio.run(execute())

    assert report.exists()
    assert len(deliveries) == 1
    assert deliveries[0].success
