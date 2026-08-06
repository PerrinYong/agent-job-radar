from datetime import datetime
from html import escape
from pathlib import Path

from agent_job_radar.config.notifications import NotificationConfig
from agent_job_radar.domain.common import new_id
from agent_job_radar.infrastructure.notifications.base import NotificationMessage


def build_report_notification(
    config: NotificationConfig,
    report_path: Path,
    *,
    message_id: str | None = None,
) -> NotificationMessage:
    report = report_path.read_text(encoding="utf-8")
    local_date = datetime.now().astimezone().date().isoformat()
    subject = f"{config.subject_prefix} {config.report_title} {local_date}"
    html_body = (
        "<!doctype html><html><body>"
        f"<h1>{escape(config.report_title)}</h1>"
        f"<pre style=\"white-space:pre-wrap;font-family:system-ui,sans-serif\">"
        f"{escape(report)}</pre>"
        "</body></html>"
    )
    return NotificationMessage(
        message_id=message_id or new_id("report"),
        subject=subject,
        text_body=report,
        html_body=html_body,
        report_path=str(report_path),
    )
