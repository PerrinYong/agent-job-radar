import asyncio
import os
import smtplib
import ssl
from collections.abc import Mapping
from email.message import EmailMessage

from agent_job_radar.config.notifications import SmtpChannelConfig, SmtpSecurity
from agent_job_radar.infrastructure.notifications.base import DeliveryResult, NotificationMessage


class SmtpNotificationProvider:
    def __init__(
        self, config: SmtpChannelConfig, environ: Mapping[str, str] | None = None
    ) -> None:
        self.config = config
        self.environ = environ if environ is not None else os.environ
        self.channel_id = config.id
        self.provider_type = config.type

    def readiness(self) -> tuple[bool, str]:
        if not self.config.authentication_required:
            return True, "ready"
        missing = [
            name
            for name in (self.config.username_env, self.config.password_env)
            if not self.environ.get(name)
        ]
        return (not missing, "ready" if not missing else f"missing_env:{','.join(missing)}")

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        ready, detail = self.readiness()
        if not ready:
            return DeliveryResult(
                channel_id=self.channel_id,
                provider=self.provider_type,
                success=False,
                error_code="missing_secret",
                detail=detail,
            )
        try:
            await asyncio.to_thread(self._send_sync, message)
            return DeliveryResult(
                channel_id=self.channel_id,
                provider=self.provider_type,
                success=True,
                detail="accepted_by_smtp_server",
            )
        except smtplib.SMTPAuthenticationError:
            error_code = "authentication_failed"
        except (TimeoutError, OSError):
            error_code = "connection_failed"
        except smtplib.SMTPException:
            error_code = "smtp_delivery_failed"
        return DeliveryResult(
            channel_id=self.channel_id,
            provider=self.provider_type,
            success=False,
            error_code=error_code,
            detail="delivery_failed_without_sensitive_error_text",
        )

    def _send_sync(self, message: NotificationMessage) -> None:
        email = EmailMessage()
        email["Subject"] = message.subject
        email["From"] = self.config.from_address
        email["To"] = ", ".join(self.config.to_addresses)
        email["Message-ID"] = (
            f"<{message.message_id}.{self.channel_id}@agent-job-radar.local>"
        )
        email.set_content(message.text_body)
        if message.html_body:
            email.add_alternative(message.html_body, subtype="html")

        context = ssl.create_default_context()
        if self.config.security is SmtpSecurity.SSL:
            client: smtplib.SMTP = smtplib.SMTP_SSL(
                self.config.resolved_host,
                self.config.resolved_port,
                timeout=self.config.timeout_seconds,
                context=context,
            )
        else:
            client = smtplib.SMTP(
                self.config.resolved_host,
                self.config.resolved_port,
                timeout=self.config.timeout_seconds,
            )
        with client:
            if self.config.security is SmtpSecurity.STARTTLS:
                client.starttls(context=context)
            if self.config.authentication_required:
                client.login(
                    self.environ[self.config.username_env],
                    self.environ[self.config.password_env],
                )
            client.send_message(email)
