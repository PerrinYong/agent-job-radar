from datetime import datetime, timedelta


def next_daily_wakeup(now: datetime, *, hour: int = 10, minute: int = 0) -> datetime:
    """Compute the next local wake-up; OS scheduler integration is a later adapter."""
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return candidate if candidate > now else candidate + timedelta(days=1)

