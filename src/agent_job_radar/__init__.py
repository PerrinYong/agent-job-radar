"""Agent Job Radar public package."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("agent-job-radar")
except PackageNotFoundError:  # pragma: no cover - source tree without installation
    __version__ = "0.1.0"

__all__ = ["__version__"]

