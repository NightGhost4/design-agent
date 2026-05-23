import base64
import logging
from dataclasses import dataclass
from statistics import mean

import anthropic

from .config import AgentConfig
from .utils import extract_json_from_text, with_retry

logger = logging.getLogger(__name__)


@dataclass
class CritiqueResult:
    scores: dict[str, float]
    overall: float
    strengths: list[str]
    fixes: list[dict]

    @classmethod
    def from_dict(cls, data: dict) -> "CritiqueResult":
        scores = data.get("scores", {})
        overall = data.get("overall")
        if overall is None:
            overall = mean(scores.values()) if scores else 0.0
        return cls(
            scores=scores,
            overall=float(overall),
            strengths=data.get("strengths", []),
            fixes=data.get("fixes", []),
        )


def _load_design_context(config: AgentConfig) -> str:
    """Load soul and project context files into a prompt block.

    Priority (lowest → highest): soul_path → context_path. If both exist,
    context_path overrides soul_path for any conflicting guidance.
    """
    parts: list[str] = []

    if config.soul_path and config.soul_path.exists():
        soul = config.soul_path.read_text(encoding="utf-8").strip()
        parts.append(f"DESIGN STANDARDS (baseline scoring criteria):\n{soul}")
        logger.debug("Loaded design soul from %s", config.soul_path)
    else:
        if config.soul_path:
            logger.warning("soul_path configured but not found: %s", config.soul_path)

    if config.context_path and config.context_path.exists():
        ctx = config.context_path.read_text(encoding="utf-8").strip()
        parts.append(f"PROJECT CONTEXT (highest authority — overrides soul where they conflict):\n{ctx}")
        logger.debug("Loaded project context from %s", config.context_path)

    return "\n\n".join(parts)


async def critique_screenshot(
    client: anthropic.AsyncAnthropic,
    config: AgentConfig,
    screenshot: bytes,
    brief: str,
) -> CritiqueResult:
    """Evaluate a screenshot against design standards and return a scored critique."""
    img_b64 = base64.b64encode(screenshot).decode()
    design_context = _load_design_context(config)

    context_block = f"\n\n{design_context}" if design_context else ""

    async def _call():
        return await client.messages.create(
            model=config.model_critique,
            max_tokens=config.max_tokens_critique,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": "CURRENT IMPLEMENTATION:"},
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": img_b64,
                        },
                    },
                    {"type": "text", "text": f"""You are a design director at a world-class agency.{context_block}

ORIGINAL BRIEF: {brief}

Score this implementation 1-10 on each axis:
1. Typography (hierarchy, spacing, font choices)
2. Color (palette harmony, contrast, mood)
3. Layout (whitespace, alignment, balance)
4. Polish (consistency, details, transitions)
5. Professional Feel (designed vs generated)

Scoring: 5-6 = template quality, 7 = decent, 8 = professional agency level, 9 = exceptional.

For any axis below 8, give ONE specific fix with exact CSS/Tailwind values.

Return ONLY valid JSON:
{{
  "scores": {{"typography": N, "color": N, "layout": N, "polish": N, "professional_feel": N}},
  "overall": N,
  "strengths": ["what works well"],
  "fixes": [
    {{"axis": "...", "issue": "...", "fix": "exact CSS/tailwind change", "priority": 1}}
  ]
}}"""},
                ],
            }],
        )

    response = await with_retry(_call)
    raw = extract_json_from_text(response.content[0].text)
    result = CritiqueResult.from_dict(raw)
    logger.info(
        "Critique scores: %s (overall: %.1f)",
        {k: v for k, v in result.scores.items()},
        result.overall,
    )
    return result
