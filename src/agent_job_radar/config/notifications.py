from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class SmtpSecurity(StrEnum):
    STARTTLS = "starttls"
    SSL = "ssl"


class NotificationChannelBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    enabled: bool = True


class SmtpChannelConfig(NotificationChannelBase):
    type: Literal["gmail_smtp", "outlook_smtp", "netease_163_smtp", "smtp"]
    host: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)
    security: SmtpSecurity = SmtpSecurity.STARTTLS
    username_env: str = "AGENT_JOB_RADAR_SMTP_USERNAME"
    password_env: str = "AGENT_JOB_RADAR_SMTP_PASSWORD"
    authentication_required: bool = True
    from_address: str
    to_addresses: list[str] = Field(min_length=1)
    timeout_seconds: float = Field(default=20, gt=0, le=120)

    @model_validator(mode="before")
    @classmethod
    def default_netease_security(cls, data: object) -> object:
        if isinstance(data, dict) and data.get("type") == "netease_163_smtp":
            data = dict(data)
            data.setdefault("security", SmtpSecurity.SSL)
        return data

    @model_validator(mode="after")
    def validate_custom_host(self) -> "SmtpChannelConfig":
        if self.type == "smtp" and not self.host:
            raise ValueError("Custom SMTP channel requires host")
        addresses = [self.from_address, *self.to_addresses]
        if any("@" not in address for address in addresses):
            raise ValueError("SMTP addresses must contain @")
        if self.type != "smtp" and not self.authentication_required:
            raise ValueError("SMTP presets require authentication")
        if self.type == "netease_163_smtp" and self.security is not SmtpSecurity.SSL:
            raise ValueError("NetEase 163 SMTP preset requires SSL")
        return self

    @property
    def resolved_host(self) -> str:
        if self.type == "gmail_smtp":
            return "smtp.gmail.com"
        if self.type == "outlook_smtp":
            return "smtp.office365.com"
        if self.type == "netease_163_smtp":
            return "smtp.163.com"
        assert self.host is not None
        return self.host

    @property
    def resolved_port(self) -> int:
        if self.port is not None:
            return self.port
        return 465 if self.security is SmtpSecurity.SSL else 587


class FeishuChannelConfig(NotificationChannelBase):
    type: Literal["feishu"]
    webhook_url_env: str = "AGENT_JOB_RADAR_FEISHU_WEBHOOK_URL"
    timeout_seconds: float = Field(default=20, gt=0, le=120)


class WeComChannelConfig(NotificationChannelBase):
    type: Literal["wecom"]
    webhook_url_env: str = "AGENT_JOB_RADAR_WECOM_WEBHOOK_URL"
    timeout_seconds: float = Field(default=20, gt=0, le=120)


class TelegramChannelConfig(NotificationChannelBase):
    type: Literal["telegram"]
    bot_token_env: str = "AGENT_JOB_RADAR_TELEGRAM_BOT_TOKEN"
    chat_id_env: str = "AGENT_JOB_RADAR_TELEGRAM_CHAT_ID"
    timeout_seconds: float = Field(default=20, gt=0, le=120)


NotificationChannelConfig = Annotated[
    SmtpChannelConfig | FeishuChannelConfig | WeComChannelConfig | TelegramChannelConfig,
    Field(discriminator="type"),
]


class NotificationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1"
    enabled: bool = False
    subject_prefix: str = "[Agent Job Radar]"
    report_title: str = "求职雷达运行报告"
    channels: list[NotificationChannelConfig] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def ignore_legacy_runtime_fields(cls, data: object) -> object:
        if isinstance(data, dict) and "send_on_dry_run" in data:
            data = dict(data)
            data.pop("send_on_dry_run")
        return data

    @model_validator(mode="after")
    def unique_channel_ids(self) -> "NotificationConfig":
        ids = [channel.id for channel in self.channels]
        if len(ids) != len(set(ids)):
            raise ValueError("Notification channel ids must be unique")
        return self


def load_notification_config(workspace: Path) -> NotificationConfig:
    path = workspace / "config" / "notifications.yaml"
    if not path.exists():
        return NotificationConfig()
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return NotificationConfig.model_validate(raw or {})
