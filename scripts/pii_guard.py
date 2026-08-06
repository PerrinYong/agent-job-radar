"""Conservative public-repository PII and secret guard."""

from __future__ import annotations

import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {
    ".cfg",
    ".ini",
    ".json",
    ".jsonl",
    ".md",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}
SKIP_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
SKIP_FILES = {"uv.lock", "pii_guard.py"}
PATTERNS = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "bearer-token": re.compile(r"(?i)authorization\s*[:=]\s*bearer\s+[A-Za-z0-9._~+/=-]{12,}"),
    "mainland-mobile": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "mainland-id": re.compile(r"(?<!\d)\d{17}[0-9Xx](?!\d)"),
    "personal-email": re.compile(
        r"(?i)\b[A-Z0-9._%+-]+@(?!example\.(?:com|org)|test\.invalid)[A-Z0-9.-]+\.[A-Z]{2,}\b"
    ),
    "windows-user-path": re.compile(r"(?i)[A-Z]:\\Users\\[^\\\s]+\\"),
}


def candidate_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    return [
        path
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix.lower() in TEXT_SUFFIXES
        and path.name not in SKIP_FILES
        and not any(part in SKIP_PARTS for part in path.parts)
    ]


def scan(root: Path) -> list[str]:
    findings: list[str] = []
    for path in candidate_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append(f"{path}:{line}: {name}")
    return findings


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    findings = scan(root.resolve())
    if findings:
        print("PII guard failed:")
        print("\n".join(findings))
        return 1
    print(f"PII guard passed: {root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

