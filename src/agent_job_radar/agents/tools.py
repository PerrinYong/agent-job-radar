import hashlib
import json
from enum import StrEnum
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field

from agent_job_radar.domain.common import AutonomyLevel


class RiskLevel(StrEnum):
    READ_PUBLIC = "read_public"
    READ_PRIVATE_MINIMAL = "read_private_minimal"
    LOCAL_STATE_WRITE = "local_state_write"
    BROWSER_AUTHENTICATED = "browser_authenticated"
    SEND_NOTIFICATION = "send_notification"
    DRAFT_EXTERNAL_CONTENT = "draft_external_content"
    SEND_EMAIL = "send_email"
    SUBMIT_APPLICATION = "submit_application"
    MODIFY_SECURITY_POLICY = "modify_security_policy"


class ToolContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    tool_call_id: str
    autonomy_level: AutonomyLevel
    scopes: set[str] = Field(default_factory=set)


class AgentTool(Protocol):
    name: str
    risk_level: RiskLevel
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]

    async def invoke(self, context: ToolContext, args: BaseModel) -> BaseModel: ...


def hash_tool_arguments(arguments: BaseModel | dict[str, Any]) -> str:
    value = arguments.model_dump(mode="json") if isinstance(arguments, BaseModel) else arguments
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, AgentTool] = {}

    def register(self, tool: AgentTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> AgentTool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {name}") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))
