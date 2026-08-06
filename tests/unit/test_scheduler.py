from datetime import datetime, timedelta, timezone

from agent_job_radar.infrastructure.scheduler.wakeup import next_daily_wakeup


def test_next_wakeup_uses_the_callers_local_timezone() -> None:
    local_timezone = timezone(timedelta(hours=8))
    now = datetime(2026, 8, 6, 11, 30, tzinfo=local_timezone)

    result = next_daily_wakeup(now)

    assert result == datetime(2026, 8, 7, 10, 0, tzinfo=local_timezone)
