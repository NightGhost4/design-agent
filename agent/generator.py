import logging

import anthropic

from .config import AgentConfig
from .utils import strip_code_fences, with_retry

logger = logging.getLogger(__name__)


async def generate_component(
    client: anthropic.AsyncAnthropic,
    config: AgentConfig,
    brief: str,
) -> str:
    """Generate initial React/Tailwind component code from a design brief."""
    logger.debug("Generating component for brief: %s", brief[:80])

    async def _call():
        return await client.messages.create(
            model=config.model_generate,
            max_tokens=config.max_tokens_generate,
            messages=[{
                "role": "user",
                "content": f"""You are a senior UI engineer at a top design agency.

BRIEF: {brief}

Design principles:
- Generous whitespace (much more than default)
- Max 2-3 font sizes, clear weight hierarchy
- 1 primary color, 1 accent, rest neutrals
- Subtle gradients, shadows, and transitions
- Mobile-responsive (Tailwind breakpoints)

Write a React component (function Component()) using Tailwind CSS.
No imports — React is a global. Return ONLY the code. No markdown fences.""",
            }],
        )

    response = await with_retry(_call)
    code = strip_code_fences(response.content[0].text)
    logger.info("Generated %d chars of component code", len(code))
    return code
