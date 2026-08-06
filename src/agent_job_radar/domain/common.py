from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


class AutonomyLevel(StrEnum):
    EXPLAIN_ONLY = "L0"
    READ_ONLY = "L1"
    LOCAL_WRITE = "L2"
    DRAFT_EXTERNAL_ACTION = "L3"
    EXECUTE_EXTERNAL_ACTION = "L4"

