from pathlib import Path

from agent_job_radar.config.private_profile import load_private_profile
from agent_job_radar.infrastructure.workspace import initialize_workspace


def test_generated_private_profile_matches_public_schemas(tmp_path: Path) -> None:
    paths = initialize_workspace(tmp_path / "private")

    bundle = load_private_profile(paths.root)

    assert bundle.candidate.schema_version == "1"
    assert bundle.personality.working_style.collaboration == []
    assert bundle.pursuits.long_term_direction == []
    assert bundle.evidence.sources == []
    assert bundle.portfolio.items == []
