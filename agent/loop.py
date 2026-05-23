import json
import logging
from dataclasses import dataclass
from pathlib import Path

import anthropic

from .config import AgentConfig
from .critic import CritiqueResult, critique_screenshot
from .generator import generate_component
from .refiner import refine_component
from .renderer import render_and_screenshot

logger = logging.getLogger(__name__)


@dataclass
class LoopResult:
    final_code: str
    final_critique: CritiqueResult
    iterations_run: int
    reached_threshold: bool


async def run_loop(
    brief: str,
    config: AgentConfig | None = None,
    output_dir: str | Path = "output",
) -> LoopResult:
    """Run the full generate → render → critique → refine loop for a design brief."""
    if config is None:
        config = AgentConfig()

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    client = anthropic.AsyncAnthropic()

    logger.info("Starting design loop")
    logger.info("Brief: %s", brief)
    logger.info(
        "Quality threshold: %.1f | Max iterations: %d",
        config.quality_threshold,
        config.max_iterations,
    )

    code = await generate_component(client, config, brief)
    (output_path / "code_v1.tsx").write_text(code, encoding="utf-8")

    critique: CritiqueResult | None = None
    iterations_run = 0
    reached_threshold = False

    for i in range(1, config.max_iterations + 1):
        iterations_run = i
        logger.info("── Iteration %d/%d ──", i, config.max_iterations)

        screenshot = await render_and_screenshot(config, code, f"render_v{i}", output_path)
        (output_path / f"screenshot_v{i}.png").write_bytes(screenshot)

        critique = await critique_screenshot(client, config, screenshot, brief)
        (output_path / f"critique_v{i}.json").write_text(
            json.dumps(
                {
                    "scores": critique.scores,
                    "overall": critique.overall,
                    "strengths": critique.strengths,
                    "fixes": critique.fixes,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        if critique.overall >= config.quality_threshold:
            logger.info("Quality threshold met: %.1f/10", critique.overall)
            reached_threshold = True
            break

        if i < config.max_iterations:
            code = await refine_component(client, config, code, screenshot, critique)
            (output_path / f"code_v{i + 1}.tsx").write_text(code, encoding="utf-8")

    assert critique is not None
    logger.info(
        "Loop complete — %d iteration(s), final score %.1f/10",
        iterations_run,
        critique.overall,
    )

    return LoopResult(
        final_code=code,
        final_critique=critique,
        iterations_run=iterations_run,
        reached_threshold=reached_threshold,
    )
