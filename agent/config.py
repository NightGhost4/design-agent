import logging
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AgentConfig:
    model_generate: str = "claude-haiku-4-5-20251001"
    model_critique: str = "claude-sonnet-4-6"
    max_tokens_generate: int = 4096
    max_tokens_critique: int = 1500
    max_tokens_refine: int = 4096
    quality_threshold: float = 8.0
    max_iterations: int = 7
    viewport_desktop: tuple[int, int] = field(default_factory=lambda: (1440, 900))
    viewport_mobile: tuple[int, int] = field(default_factory=lambda: (390, 844))
    render_wait_ms: int = 3000
    # Design context loaded into the critic prompt. soul_path is the baseline
    # scoring standard; context_path is optional per-project overrides
    # (see soul/design-context.template.md). Set either to None to skip.
    soul_path: Path | None = field(default_factory=lambda: Path("soul/design-soul.md"))
    context_path: Path | None = field(default_factory=lambda: Path("design-context.md"))
    # Raise RenderError if the browser reports uncaught JS exceptions
    raise_on_render_errors: bool = True


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )
