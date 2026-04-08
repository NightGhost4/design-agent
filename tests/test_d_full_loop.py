"""
Test D: Full design loop — generate → screenshot → critique → refine → screenshot → critique.
This is the complete proof-of-concept. Runs 2 iterations to validate the feedback loop works.

Run Tests A-C first to verify individual pieces.
"""
import asyncio
import json
import base64
from pathlib import Path
from datetime import datetime

import anthropic
from playwright.async_api import async_playwright


# ──────────────────────────────────────────────
# RENDERING
# ──────────────────────────────────────────────

async def render_and_screenshot(component_code: str, name: str) -> bytes:
    """Render a React/Tailwind component and return PNG bytes."""
    html = f"""<!DOCTYPE html>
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

    tmp = Path(f"tests/{name}.html")
    tmp.write_text(html, encoding="utf-8")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 900})

        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))

        await page.goto(f"file:///{tmp.resolve()}")
        await page.wait_for_timeout(3000)

        screenshot = await page.screenshot(full_page=True)
        await browser.close()

    if errors:
        print(f"  Browser errors: {errors[:3]}")

    return screenshot


# ──────────────────────────────────────────────
# GENERATION
# ──────────────────────────────────────────────

async def generate_component(client: anthropic.AsyncAnthropic, brief: str) -> str:
    """Generate initial component code."""
    response = await client.messages.create(
        model="claude-sonnet-4-6-20250514",
        max_tokens=4096,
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
    code = response.content[0].text
    if "```" in code:
        lines = code.split("\n")
        code = "\n".join(l for l in lines if not l.strip().startswith("```"))
    return code


# ──────────────────────────────────────────────
# CRITIQUE
# ──────────────────────────────────────────────

async def critique_screenshot(
    client: anthropic.AsyncAnthropic,
    screenshot: bytes,
    brief: str,
) -> dict:
    """Claude evaluates the screenshot and returns scores + fixes."""
    img_b64 = base64.b64encode(screenshot).decode()

    response = await client.messages.create(
        model="claude-sonnet-4-6-20250514",  # Using Sonnet for testing (cheaper)
        max_tokens=1500,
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
                {"type": "text", "text": f"""You are a design director at a world-class agency.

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

    text = response.content[0].text
    # Handle markdown fencing
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    return json.loads(text)


# ──────────────────────────────────────────────
# REFINE
# ──────────────────────────────────────────────

async def refine_component(
    client: anthropic.AsyncAnthropic,
    code: str,
    screenshot: bytes,
    critique: dict,
) -> str:
    """Refine the component based on visual critique."""
    img_b64 = base64.b64encode(screenshot).decode()
    fixes_text = "\n".join(
        f"- [{f['axis']}] {f['issue']} -> FIX: {f['fix']}"
        for f in sorted(critique.get("fixes", []), key=lambda x: x.get("priority", 99))
    )

    response = await client.messages.create(
        model="claude-sonnet-4-6-20250514",
        max_tokens=4096,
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
CURRENT SCORES: {json.dumps(critique['scores'])} (overall: {critique['overall']})

REQUIRED FIXES (priority order):
{fixes_text}

CURRENT CODE:
{code}

Apply the fixes. Focus on the top 2-3. Do NOT regress on areas that score well.
Return ONLY the updated code. No markdown fences. No explanation."""},
            ],
        }],
    )
    refined = response.content[0].text
    if "```" in refined:
        lines = refined.split("\n")
        refined = "\n".join(l for l in lines if not l.strip().startswith("```"))
    return refined


# ──────────────────────────────────────────────
# MAIN TEST
# ──────────────────────────────────────────────

async def main():
    client = anthropic.AsyncAnthropic()

    brief = (
        "Hero section for a modern medical content platform. "
        "Dark mode, calming blue-to-indigo gradient, bold 48px+ heading, "
        "one-line subtitle, single prominent CTA button, "
        "subtle decorative element (gradient orb or mesh). "
        "Should feel trustworthy, clean, and premium."
    )

    output_dir = Path("tests/full_loop")
    output_dir.mkdir(parents=True, exist_ok=True)

    iterations = 3
    total_input_tokens = 0
    total_output_tokens = 0

    print("=" * 60)
    print("VISUAL DESIGN AGENT — FULL LOOP TEST")
    print(f"Brief: {brief}")
    print(f"Iterations: {iterations}")
    print("=" * 60)

    # --- Generate initial component ---
    print("\n[1/{}] Generating initial component...".format(iterations))
    code = await generate_component(client, brief)
    (output_dir / "code_v1.tsx").write_text(code, encoding="utf-8")
    print(f"  Generated {len(code)} chars")

    for i in range(1, iterations + 1):
        print(f"\n{'─' * 40}")
        print(f"ITERATION {i}/{iterations}")
        print(f"{'─' * 40}")

        # --- Screenshot ---
        print(f"  Rendering...")
        screenshot = await render_and_screenshot(code, f"full_loop/render_v{i}")
        (output_dir / f"screenshot_v{i}.png").write_bytes(screenshot)
        print(f"  Saved screenshot_v{i}.png ({len(screenshot):,} bytes)")

        # --- Critique ---
        print(f"  Critiquing...")
        critique = await critique_screenshot(client, screenshot, brief)
        (output_dir / f"critique_v{i}.json").write_text(
            json.dumps(critique, indent=2), encoding="utf-8"
        )

        scores = critique["scores"]
        overall = critique["overall"]
        print(f"  Scores: {json.dumps(scores)}")
        print(f"  Overall: {overall}/10")

        if critique.get("strengths"):
            print(f"  Strengths: {', '.join(critique['strengths'][:2])}")

        if critique.get("fixes"):
            print(f"  Fixes needed ({len(critique['fixes'])}):")
            for f in critique["fixes"][:3]:
                print(f"    - [{f['axis']}] {f['fix']}")

        # --- Check if we should stop ---
        if overall >= 8.0:
            print(f"\n  QUALITY THRESHOLD MET ({overall}/10)")
            break

        if i < iterations:
            # --- Refine ---
            print(f"  Refining...")
            code = await refine_component(client, code, screenshot, critique)
            (output_dir / f"code_v{i + 1}.tsx").write_text(code, encoding="utf-8")
            print(f"  Refined: {len(code)} chars")

    # --- Summary ---
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)
    print(f"Output dir: {output_dir.resolve()}")
    print(f"\nFiles generated:")
    for f in sorted(output_dir.iterdir()):
        print(f"  {f.name} ({f.stat().st_size:,} bytes)")

    print(f"""
WHAT TO CHECK:
  1. Open screenshot_v1.png — this is the first attempt
  2. Open critique_v1.json — see what Claude thought was wrong
  3. Open screenshot_v2.png — did the refinement improve it?
  4. Compare v1 → v2 → v3 side by side

  If the scores trend upward and the screenshots visibly improve,
  the feedback loop is working. That's the whole concept proven.
""")


asyncio.run(main())
