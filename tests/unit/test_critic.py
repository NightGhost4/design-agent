"""Unit tests for agent.critic._load_design_context."""

import pytest
from pathlib import Path
from agent.config import AgentConfig
from agent.critic import _load_design_context


def test_load_design_context_both_missing(tmp_path):
    """Returns empty string when neither soul nor context file exists."""
    config = AgentConfig(
        soul_path=tmp_path / "nonexistent-soul.md",
        context_path=tmp_path / "nonexistent-context.md",
    )
    result = _load_design_context(config)
    assert result == ""


def test_load_design_context_soul_only(tmp_path):
    """Returns soul content labelled as DESIGN STANDARDS when only soul exists."""
    soul_file = tmp_path / "soul.md"
    soul_file.write_text("Typography matters.", encoding="utf-8")

    config = AgentConfig(
        soul_path=soul_file,
        context_path=tmp_path / "nonexistent.md",
    )
    result = _load_design_context(config)

    assert "DESIGN STANDARDS" in result
    assert "Typography matters." in result
    assert "PROJECT CONTEXT" not in result


def test_load_design_context_context_only(tmp_path):
    """Returns context content labelled as PROJECT CONTEXT when only context exists."""
    ctx_file = tmp_path / "design-context.md"
    ctx_file.write_text("Match the Stripe aesthetic.", encoding="utf-8")

    config = AgentConfig(
        soul_path=tmp_path / "nonexistent.md",
        context_path=ctx_file,
    )
    result = _load_design_context(config)

    assert "PROJECT CONTEXT" in result
    assert "Match the Stripe aesthetic." in result
    assert "DESIGN STANDARDS" not in result


def test_load_design_context_both_present(tmp_path):
    """Both files load when both exist; soul appears before context."""
    soul_file = tmp_path / "soul.md"
    soul_file.write_text("Soul content.", encoding="utf-8")

    ctx_file = tmp_path / "context.md"
    ctx_file.write_text("Context content.", encoding="utf-8")

    config = AgentConfig(soul_path=soul_file, context_path=ctx_file)
    result = _load_design_context(config)

    assert "DESIGN STANDARDS" in result
    assert "PROJECT CONTEXT" in result
    assert result.index("DESIGN STANDARDS") < result.index("PROJECT CONTEXT")


def test_load_design_context_none_paths():
    """Setting both paths to None returns empty string without errors."""
    config = AgentConfig(soul_path=None, context_path=None)
    result = _load_design_context(config)
    assert result == ""


def test_load_design_context_strips_whitespace(tmp_path):
    """Trailing whitespace in files is stripped before including in prompt."""
    soul_file = tmp_path / "soul.md"
    soul_file.write_text("  Soul content.  \n\n", encoding="utf-8")

    config = AgentConfig(soul_path=soul_file, context_path=None)
    result = _load_design_context(config)

    assert "Soul content." in result
    assert not result.endswith("  ")


def test_agent_config_context_path_default():
    """context_path defaults to design-context.md (auto-discovery)."""
    config = AgentConfig()
    assert config.context_path == Path("design-context.md")
