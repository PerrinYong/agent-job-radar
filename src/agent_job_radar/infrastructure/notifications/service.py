import os
from collections.abc import Mapping

import httpx

from agent_job_radar.config.notifications import (
    FeishuChannelConfig,
    NotificationConfig,
    SmtpChannelConfig,
    TelegramChannelConfig,
    WeComChannelConfig,
)
from agent_job_radar.infrastructure.notifications.base import (
    DeliveryResult,
    NotificationMessage,
    NotificationProvider,
)
from agent_job_radar.infrastructure.notifications.smtp import SmtpNotificationProvider
from agent_job_radar.infrastructure.notifications.webhooks import (
    FeishuNotificationProvider,
    TelegramNotificationProvider,
    WeComNotificationProvider,
)


class NotificationService:
    def __init__(
        self,
        config: NotificationConfig,
        environ: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self.environ = environ if environ is not None else os.environ
        self.providers: list[NotificationProvider] = []
        for channel in config.channels:
            if not channel.enabled:
                continue
            provider: NotificationProvider
            if isinstance(channel, SmtpChannelConfig):
                provider = SmtpNotificationProvider(channel, self.environ)
            elif isinstance(channel, FeishuChannelConfig):
                provider = FeishuNotificationProvider(channel, self.environ, http_client)
            elif isinstance(channel, WeComChannelConfig):
                provider = WeComNotificationProvider(channel, self.environ, http_client)
            elif isinstance(channel, TelegramChannelConfig):
                provider = TelegramNotificationProvider(channel, self.environ, http_client)
            else:  # pragma: no cover - discriminated schema prevents this
                raise TypeError(f"Unsupported notification channel: {type(channel).__name__}")
            self.providers.append(provider)

    def status(self) -> list[dict[str, object]]:
        result: list[dict[str, object]] = []
        for provider in self.providers:
            ready, detail = provider.readiness()
            result.append(
                {
                    "channel_id": provider.channel_id,
                    "provider": provider.provider_type,
                    "ready": ready,
                    "detail": detail,
                }
            )
        return result

    async def send(self, message: NotificationMessage) -> list[DeliveryResult]:
        if not self.config.enabled:
            return []
        deliveries: list[DeliveryResult] = []
        for provider in self.providers:
            try:
                delivery = await provider.send(message)
            except Exception:  # Provider isolation; raw exceptions may contain secrets.
                delivery = DeliveryResult(
                    channel_id=provider.channel_id,
                    provider=provider.provider_type,
                    success=False,
                    error_code="provider_internal_error",
                    detail="delivery_failed_without_sensitive_error_text",
                )
            deliveries.append(delivery)
        return deliveries
