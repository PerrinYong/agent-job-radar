from datetime import datetime
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ContentType(StrEnum):
    HTML = "html"
    JSON = "json"
    MARKDOWN = "markdown"
    TEXT = "text"


class SearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keywords: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)


class SourceJobRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    source_job_id: str
    url: HttpUrl


class RawJobPosting(SourceJobRef):
    title: str | None = None
    company: str | None = None
    location: str | None = None
    published_at: datetime | None = None
    raw_content: str
    content_type: ContentType
    retrieved_at: datetime


class DiscoveryPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[SourceJobRef] = Field(default_factory=list)
    next_cursor: str | None = None


class SourceHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    message: str | None = None


class JobSource(Protocol):
    source_id: str

    async def discover(
        self, query: SearchQuery, cursor: str | None = None
    ) -> DiscoveryPage: ...

    async def fetch(self, ref: SourceJobRef) -> RawJobPosting: ...

    async def health_check(self) -> SourceHealth: ...

