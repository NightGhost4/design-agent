import re
import json
import asyncio
import logging
from typing import Any

import anthropic

logger = logging.getLogger(__name__)


def extract_json_from_text(text: str) -> dict:
    """Parse JSON from a Claude response that may or may not be wrapped in markdown fences."""
    stripped = text.strip()

    # Try 1: plain JSON
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass

    # Try 2: extract from markdown fences
    if "```" in stripped:
        parts = stripped.split("```")
        for part in parts:
            candidate = part.strip()
            if candidate.startswith("json"):
                candidate = candidate[4:].strip()
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue

    raise ValueError(f"Could not extract valid JSON from response: {stripped[:200]!r}")


def strip_code_fences(code: str) -> str:
    """Remove markdown code fence lines from generated code."""
    return re.sub(r"^```\w*\n?|^```$", "", code, flags=re.MULTILINE).strip()


def build_html_template(component_code: str) -> str:
    """Wrap a React/Tailwind component in a full browser-renderable HTML document."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Inter', system-ui, sans-serif; }}
    </style>
</head>
<body>
    <div id="root"></div>
    <script type="text/babel">
        {component_code}
        const root = ReactDOM.createRoot(document.getElementById('root'));
        root.render(React.createElement(Component));
    </script>
</body>
</html>"""


async def with_retry(fn, max_attempts: int = 3, base_delay: float = 1.0) -> Any:
    """Retry an async callable on rate limit errors with exponential backoff."""
    for attempt in range(max_attempts):
        try:
            return await fn()
        except anthropic.RateLimitError:
            if attempt == max_attempts - 1:
                raise
            delay = base_delay * (2 ** attempt)
            logger.warning(
                "Rate limited — retrying in %.1fs (attempt %d/%d)",
                delay, attempt + 1, max_attempts,
            )
            await asyncio.sleep(delay)
        except anthropic.APIError:
            raise
