import asyncio
import smtplib
from email.message import EmailMessage

import pytest

from agent_job_radar.config.notifications import (
    FeishuChannelConfig,
    NotificationConfig,
    SmtpChannelConfig,
)
from agent_job_radar.infrastructure.notifications.base import NotificationMessage
from agent_job_radar.infrastructure.notifications.smtp import SmtpNotificationProvider
from agent_job_radar.infrastructure.notifications.webhooks import FeishuNotificationProvider


def test_gmail_and_outlook_presets_use_documented_hosts() -> None:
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

    assert gmail.resolved_host == "smtp.gmail.com"
    assert gmail.resolved_port == 587
    assert outlook.resolved_host == "smtp.office365.com"
    assert outlook.resolved_port == 587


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
        run_id="run_synthetic",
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


def test_feishu_provider_rejects_nonofficial_webhook_host() -> None:
    channel = FeishuChannelConfig(id="feishu", type="feishu", webhook_url_env="HOOK")
    provider = FeishuNotificationProvider(
        channel, {"HOOK": "https://example.com/not-an-official-hook"}
    )
    message = NotificationMessage(
        run_id="run_synthetic",
        subject="Synthetic",
        text_body="Synthetic",
        report_path="synthetic.md",
    )

    result = asyncio.run(provider.send(message))

    assert not result.success
    assert result.error_code == "invalid_endpoint"
