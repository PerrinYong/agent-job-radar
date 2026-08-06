import asyncio
import json
import smtplib
from email.message import EmailMessage

import httpx
import pytest

from agent_job_radar.config.notifications import (
    FeishuChannelConfig,
    NotificationConfig,
    SmtpChannelConfig,
    SmtpSecurity,
    WeComChannelConfig,
)
from agent_job_radar.infrastructure.notifications.base import (
    DeliveryResult,
    NotificationMessage,
)
from agent_job_radar.infrastructure.notifications.smtp import SmtpNotificationProvider
from agent_job_radar.infrastructure.notifications.webhooks import (
    FeishuNotificationProvider,
    WeComNotificationProvider,
)


def test_smtp_presets_use_documented_hosts_and_secure_defaults() -> None:
    gmail = SmtpChannelConfig(
        id="gmail",
        type="gmail_smtp",
        from_address="sender@example.com",
        to_addresses=["recipient@example.com"],
    )
    outlook = SmtpChannelConfig(
        id="outlook",
        type="outlook_smtp",
        from_address="sender@example.com",
        to_addresses=["recipient@example.com"],
    )
    netease = SmtpChannelConfig(
        id="netease",
        type="netease_163_smtp",
        from_address="sender@example.com",
        to_addresses=["recipient@example.com"],
    )

    assert gmail.resolved_host == "smtp.gmail.com"
    assert gmail.resolved_port == 587
    assert outlook.resolved_host == "smtp.office365.com"
    assert outlook.resolved_port == 587
    assert netease.resolved_host == "smtp.163.com"
    assert netease.security is SmtpSecurity.SSL
    assert netease.resolved_port == 465


def test_netease_preset_rejects_starttls() -> None:
    with pytest.raises(ValueError, match="NetEase 163 SMTP preset requires SSL"):
        SmtpChannelConfig(
            id="netease",
            type="netease_163_smtp",
            security="starttls",
            from_address="sender@example.com",
            to_addresses=["recipient@example.com"],
        )


def test_smtp_provider_sends_plain_and_html_message(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[EmailMessage] = []

    class FakeSmtp:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def __enter__(self) -> "FakeSmtp":
            return self

        def __exit__(self, *args: object) -> None:
            pass

        def starttls(self, **kwargs: object) -> None:
            pass

        def login(self, username: str, password: str) -> None:
            assert username == "synthetic-user"
            assert password == "synthetic-secret"

        def send_message(self, message: EmailMessage) -> None:
            sent.append(message)

    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    channel = SmtpChannelConfig(
        id="gmail",
        type="gmail_smtp",
        from_address="sender@example.com",
        to_addresses=["recipient@example.com"],
    )
    provider = SmtpNotificationProvider(
        channel,
        {
            "AGENT_JOB_RADAR_SMTP_USERNAME": "synthetic-user",
            "AGENT_JOB_RADAR_SMTP_PASSWORD": "synthetic-secret",
        },
    )
    message = NotificationMessage(
        message_id="message_synthetic",
        subject="[Agent Job Radar] Synthetic report",
        text_body="Synthetic body",
        html_body="<p>Synthetic body</p>",
        report_path="synthetic.md",
    )

    result = asyncio.run(provider.send(message))

    assert result.success
    assert len(sent) == 1
    assert sent[0]["Subject"] == message.subject
    assert sent[0].is_multipart()


def test_notification_config_rejects_duplicate_channel_ids() -> None:
    raw = {
        "enabled": True,
        "channels": [
            {"id": "daily", "type": "feishu"},
            {"id": "daily", "type": "telegram"},
        ],
    }

    try:
        NotificationConfig.model_validate(raw)
    except ValueError as exc:
        assert "channel ids must be unique" in str(exc)
    else:  # pragma: no cover - assertion branch
        raise AssertionError("Duplicate channel ids were accepted")


def test_notification_config_ignores_legacy_runtime_flag() -> None:
    config = NotificationConfig.model_validate(
        {"enabled": False, "send_on_dry_run": True, "channels": []}
    )

    assert config.enabled is False
    assert "send_on_dry_run" not in config.model_dump()


def test_feishu_provider_rejects_nonofficial_webhook_host() -> None:
    channel = FeishuChannelConfig(id="feishu", type="feishu", webhook_url_env="HOOK")
    provider = FeishuNotificationProvider(
        channel, {"HOOK": "https://example.com/not-an-official-hook"}
    )
    message = NotificationMessage(
        message_id="message_synthetic",
        subject="Synthetic",
        text_body="Synthetic",
        report_path="synthetic.md",
    )

    result = asyncio.run(provider.send(message))

    assert not result.success
    assert result.error_code == "invalid_endpoint"


def test_wecom_provider_sends_to_official_endpoint_and_limits_utf8_bytes() -> None:
    webhook = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=synthetic"
    channel = WeComChannelConfig(id="wecom", type="wecom", webhook_url_env="HOOK")

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == webhook
        payload = json.loads(request.content)
        assert payload["msgtype"] == "text"
        assert len(payload["text"]["content"].encode("utf-8")) <= 2048
        return httpx.Response(200, json={"errcode": 0, "errmsg": "ok"})

    async def execute() -> DeliveryResult:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = WeComNotificationProvider(channel, {"HOOK": webhook}, client)
            message = NotificationMessage(
                message_id="message_synthetic",
                subject="Synthetic",
                text_body="求职报告" * 1000,
                report_path="synthetic.md",
            )
            return await provider.send(message)

    result = asyncio.run(execute())

    assert result.success


def test_wecom_provider_rejects_nonofficial_webhook_endpoint() -> None:
    channel = WeComChannelConfig(id="wecom", type="wecom", webhook_url_env="HOOK")
    provider = WeComNotificationProvider(
        channel,
        {"HOOK": "https://qyapi.weixin.qq.com/cgi-bin/other/send?key=synthetic"},
    )
    message = NotificationMessage(
        message_id="message_synthetic",
        subject="Synthetic",
        text_body="Synthetic",
        report_path="synthetic.md",
    )

    result = asyncio.run(provider.send(message))

    assert not result.success
    assert result.error_code == "invalid_endpoint"
