import base64
import json
import logging

import anthropic

from .config import AgentConfig
from .critic import CritiqueResult
from .utils import strip_code_fences, with_retry

logger = logging.getLogger(__name__)


async def refine_component(
    client: anthropic.AsyncAnthropic,
    config: AgentConfig,
    code: str,
    screenshot: bytes,
    critique: CritiqueResult,
) -> str:
    """Apply critique fixes to the component, constrained to not regress well-scoring axes."""
    img_b64 = base64.b64encode(screenshot).decode()
    fixes_text = "\n".join(
        f"- [{f['axis']}] {f['issue']} -> FIX: {f['fix']}"
        for f in sorted(critique.fixes, key=lambda x: x.get("priority", 99))
    )

    async def _call():
        return await client.messages.create(
            model=config.model_generate,
            max_tokens=config.max_tokens_refine,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": "CURRENT OUTPUT (screenshot):"},
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": img_b64,
                        },
                    },
                    {"type": "text", "text": f"""
CURRENT SCORES: {json.dumps(critique.scores)} (overall: {critique.overall})

REQUIRED FIXES (priority order):
{fixes_text}

CURRENT CODE:
{code}

Apply the fixes. Focus on the top 2-3. Do NOT regress on areas that score well.
Return ONLY the updated code. No markdown fences. No explanation."""},
                ],
            }],
        )

    response = await with_retry(_call)
    refined = strip_code_fences(response.content[0].text)
    logger.info("Refined component: %d chars", len(refined))
    return refined
