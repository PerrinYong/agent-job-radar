import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).parents[2]
MARKDOWN_LINK = re.compile(r"\[[^]]+]\(([^)]+\.md)(?:#[^)]+)?\)")


def test_human_control_plane_is_the_primary_document() -> None:
    readme = (PROJECT_ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
    control_plane = PROJECT_ROOT / "docs" / "control-plane.zh-CN.md"

    assert control_plane.exists()
    assert "一分钟开始" in readme
    assert "`AGENTS.md`" in readme
    assert "不存在负责启动 Agent" in readme
    assert "尚未实现" in readme
    assert "docs/control-plane.zh-CN.md" in readme
    assert "docs/chat-workflow.zh-CN.md" in readme
    assert "ChatGPT/Codex" in readme


def test_local_markdown_links_resolve() -> None:
    failures: list[str] = []
    for document in PROJECT_ROOT.rglob("*.md"):
        if any(part in {".git", ".venv"} for part in document.parts):
            continue
        content = document.read_text(encoding="utf-8")
        for target in MARKDOWN_LINK.findall(content):
            if "://" in target:
                continue
            resolved = (document.parent / target).resolve()
            if not resolved.exists():
                failures.append(f"{document.relative_to(PROJECT_ROOT)} -> {target}")

    assert not failures, "Broken local Markdown links:\n" + "\n".join(failures)


def test_codex_session_is_the_only_agent_runtime() -> None:
    guidance = (PROJECT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    cli = (
        PROJECT_ROOT / "src" / "agent_job_radar" / "interfaces" / "cli" / "app.py"
    ).read_text(encoding="utf-8")

    assert re.search(r"Codex project\s+session is the Agent runtime", guidance)
    assert not any((PROJECT_ROOT / "src" / "agent_job_radar" / "agents").glob("*.py"))
    assert not any(
        (PROJECT_ROOT / "src" / "agent_job_radar" / "infrastructure" / "scheduler").glob(
            "*.py"
        )
    )
    assert '@app.command("start")' not in cli
    assert '@app.command("scan")' not in cli
    assert '@run_app.command("once")' not in cli
