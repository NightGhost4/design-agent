"""
Test C: Can Claude generate a React component that actually renders?
This tests the generation → render pipeline without the critique loop.
"""
import asyncio
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

from agent.config import AgentConfig
from agent.generator import generate_component
from agent.renderer import render_and_screenshot


async def main():
    config = AgentConfig()
    client = anthropic.AsyncAnthropic()

    brief = (
        "A modern SaaS hero section. Dark background, bold heading, "
        "one-line subtitle, single CTA button, subtle gradient. Visually striking."
    )

    print("Generating component with Claude...")
    code = await generate_component(client, config, brief)
    Path("tests/test_c_generated.tsx").write_text(code, encoding="utf-8")
    print(f"Generated {len(code)} chars of code")

    print("Rendering in headless browser...")
    screenshot = await render_and_screenshot(config, code, "test_c_output", Path("tests"))
    Path("tests/test_c_output.png").write_bytes(screenshot)

    print("\nSaved: tests/test_c_output.png")
    print("Open it — does it look like a real hero section?\n")
    print("TEST C PASSED — generation → render pipeline works.")


asyncio.run(main())
