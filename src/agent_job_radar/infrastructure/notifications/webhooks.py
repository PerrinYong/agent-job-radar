import os
from collections.abc import Mapping
from urllib.parse import parse_qs, urlparse

import httpx

from agent_job_radar.config.notifications import (
    FeishuChannelConfig,
    TelegramChannelConfig,
    WeComChannelConfig,
)
from agent_job_radar.infrastructure.notifications.base import DeliveryResult, NotificationMessage


class FeishuNotificationProvider:
    provider_type = "feishu"

    def __init__(
        self,
        config: FeishuChannelConfig,
        environ: Mapping[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self.environ = environ if environ is not None else os.environ
        self.client = client
        self.channel_id = config.id

    def readiness(self) -> tuple[bool, str]:
        ready = bool(self.environ.get(self.config.webhook_url_env))
        return ready, "ready" if ready else f"missing_env:{self.config.webhook_url_env}"

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        ready, detail = self.readiness()
        if not ready:
            return _failure(self.channel_id, self.provider_type, "missing_secret", detail)
        url = self.environ[self.config.webhook_url_env]
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in {
            "open.feishu.cn",
            "open.larksuite.com",
        }:
            return _failure(
                self.channel_id,
                self.provider_type,
                "invalid_endpoint",
                "feishu_webhook_must_use_an_official_https_host",
            )
        payload: dict[str, object] = {
            "msg_type": "text",
            "content": {"text": f"{message.subject}\n\n{message.text_body}"},
        }
        try:
            response = await _post(
                self.client, url, payload, timeout=self.config.timeout_seconds
            )
            data = response.json()
            accepted = response.is_success and data.get("code", data.get("StatusCode", 0)) == 0
        except (httpx.HTTPError, ValueError):
            accepted = False
        return (
            DeliveryResult(
                channel_id=self.channel_id,
                provider=self.provider_type,
                success=True,
                detail="accepted_by_feishu",
            )
            if accepted
            else _failure(
                self.channel_id,
                self.provider_type,
                "webhook_delivery_failed",
                "delivery_failed_without_sensitive_error_text",
            )
        )


class WeComNotificationProvider:
    provider_type = "wecom"

    def __init__(
        self,
        config: WeComChannelConfig,
        environ: Mapping[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self.environ = environ if environ is not None else os.environ
        self.client = client
        self.channel_id = config.id

    def readiness(self) -> tuple[bool, str]:
        ready = bool(self.environ.get(self.config.webhook_url_env))
        return ready, "ready" if ready else f"missing_env:{self.config.webhook_url_env}"

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        ready, detail = self.readiness()
        if not ready:
            return _failure(self.channel_id, self.provider_type, "missing_secret", detail)
        url = self.environ[self.config.webhook_url_env]
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "qyapi.weixin.qq.com"
            or parsed.path != "/cgi-bin/webhook/send"
            or not query.get("key")
        ):
            return _failure(
                self.channel_id,
                self.provider_type,
                "invalid_endpoint",
                "wecom_webhook_must_use_the_official_https_endpoint",
            )
        text = _truncate_utf8(f"{message.subject}\n\n{message.text_body}", 2048)
        payload: dict[str, object] = {
            "msgtype": "text",
            "text": {"content": text},
        }
        try:
            response = await _post(
                self.client, url, payload, timeout=self.config.timeout_seconds
            )
            data = response.json()
            accepted = response.is_success and data.get("errcode") == 0
        except (httpx.HTTPError, ValueError):
            accepted = False
        return (
            DeliveryResult(
                channel_id=self.channel_id,
                provider=self.provider_type,
                success=True,
                detail="accepted_by_wecom",
            )
            if accepted
            else _failure(
                self.channel_id,
                self.provider_type,
                "webhook_delivery_failed",
                "delivery_failed_without_sensitive_error_text",
            )
        )


class TelegramNotificationProvider:
    provider_type = "telegram"

    def __init__(
        self,
        config: TelegramChannelConfig,
        environ: Mapping[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self.environ = environ if environ is not None else os.environ
        self.client = client
        self.channel_id = config.id

    def readiness(self) -> tuple[bool, str]:
        missing = [
            name
            for name in (self.config.bot_token_env, self.config.chat_id_env)
            if not self.environ.get(name)
        ]
        return (not missing, "ready" if not missing else f"missing_env:{','.join(missing)}")

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        ready, detail = self.readiness()
        if not ready:
            return _failure(self.channel_id, self.provider_type, "missing_secret", detail)
        token = self.environ[self.config.bot_token_env]
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        text = f"{message.subject}\n\n{message.text_body}"
        payload: dict[str, object] = {
            "chat_id": self.environ[self.config.chat_id_env],
            "text": text[:4096],
            "link_preview_options": {"is_disabled": True},
        }
        try:
            response = await _post(
                self.client, url, payload, timeout=self.config.timeout_seconds
            )
            data = response.json()
            accepted = response.is_success and data.get("ok") is True
        except (httpx.HTTPError, ValueError):
            accepted = False
        return (
            DeliveryResult(
                channel_id=self.channel_id,
                provider=self.provider_type,
                success=True,
                detail="accepted_by_telegram",
            )
            if accepted
            else _failure(
                self.channel_id,
                self.provider_type,
                "webhook_delivery_failed",
                "delivery_failed_without_sensitive_error_text",
            )
        )


async def _post(
    client: httpx.AsyncClient | None,
    url: str,
    payload: dict[str, object],
    *,
    timeout: float,
) -> httpx.Response:
    if client is not None:
        return await client.post(url, json=payload, timeout=timeout)
    async with httpx.AsyncClient() as transient_client:
        return await transient_client.post(url, json=payload, timeout=timeout)


def _truncate_utf8(value: str, limit: int) -> str:
    encoded = value.encode("utf-8")
    if len(encoded) <= limit:
        return value
    return encoded[:limit].decode("utf-8", errors="ignore")


def _failure(
    channel_id: str, provider: str, error_code: str, detail: str
) -> DeliveryResult:
    return DeliveryResult(
        channel_id=channel_id,
        provider=provider,
        success=False,
        error_code=error_code,
        detail=detail,
    )
