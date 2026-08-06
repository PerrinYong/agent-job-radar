from typing import Protocol

from pydantic import BaseModel, ConfigDict


class NotificationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: str
    subject: str
    text_body: str
    html_body: str | None = None
    report_path: str


class DeliveryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel_id: str
    provider: str
    success: bool
    error_code: str | None = None
    detail: str


class NotificationProvider(Protocol):
    @property
    def channel_id(self) -> str: ...

    @property
    def provider_type(self) -> str: ...

    async def send(self, message: NotificationMessage) -> DeliveryResult: ...

    def readiness(self) -> tuple[bool, str]: ...
