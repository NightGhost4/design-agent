"""
Test B: Can Claude see a screenshot and critique it?
Run Test A first — this uses test_a_desktop.png as input.
"""
import asyncio
import base64
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

from agent.config import AgentConfig


async def main():
    screenshot_path = Path("tests/test_a_desktop.png")
    if not screenshot_path.exists():
        print("ERROR: Run test_a_screenshot.py first to generate the screenshot.")
        return

    config = AgentConfig()
    img_b64 = base64.b64encode(screenshot_path.read_bytes()).decode()
    client = anthropic.AsyncAnthropic()

    response = await client.messages.create(
        model=config.model_critique,
        max_tokens=1000,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": img_b64,
                    },
                },
                {
                    "type": "text",
                    "text": """You are a design director. Rate this UI screenshot on:
1. Typography (1-10)
2. Color (1-10)
3. Layout (1-10)
4. Polish (1-10)
5. Professional feel (1-10)

Give a one-sentence note for each axis. Then an overall score.
Be honest — this is a test page, not a real design.""",
                },
            ],
        }],
    )

    print("Claude's visual critique:")
    print("=" * 60)
    print(response.content[0].text)
    print("=" * 60)
    print(f"\nTokens — input: {response.usage.input_tokens}, output: {response.usage.output_tokens}")
    print("\nTEST B PASSED — Claude can see and evaluate screenshots.")


asyncio.run(main())
