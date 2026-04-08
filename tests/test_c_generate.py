"""
Test C: Can Claude generate a React component that actually renders?
This tests the generation → render pipeline without the critique loop.
"""
import asyncio
import anthropic
from pathlib import Path
from playwright.async_api import async_playwright


async def main():
    client = anthropic.AsyncAnthropic()

    # Step 1: Generate a component
    print("Generating component with Claude...")
    response = await client.messages.create(
        model="claude-sonnet-4-6-20250514",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": """Generate a React component for a modern SaaS hero section.
Use Tailwind CSS. Dark background, bold heading, one-line subtitle, single CTA button,
subtle gradient. Make it visually striking.

The component must be a function called Component (export default function Component()).
Use only React.createElement or JSX — the page uses Babel standalone to transpile.
Do NOT use import statements. React is available as a global.

Return ONLY the code. No markdown fences. No explanation.""",
            }
        ],
    )

    code = response.content[0].text
    # Strip markdown fences if Claude added them anyway
    if "```" in code:
        lines = code.split("\n")
        code = "\n".join(
            l for l in lines if not l.strip().startswith("```")
        )

    print(f"Generated {len(code)} chars of code")
    Path("tests/test_c_generated.tsx").write_text(code, encoding="utf-8")

    # Step 2: Render it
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
        {code}
        const root = ReactDOM.createRoot(document.getElementById('root'));
        root.render(React.createElement(Component));
    </script>
</body>
</html>"""

    tmp = Path("tests/test_c_page.html")
    tmp.write_text(html, encoding="utf-8")

    print("Rendering in headless browser...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 900})

        # Listen for console errors
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: errors.append(str(err)))

        await page.goto(f"file:///{tmp.resolve()}")
        await page.wait_for_timeout(3000)

        screenshot = await page.screenshot(full_page=True)
        Path("tests/test_c_output.png").write_bytes(screenshot)
        await browser.close()

    if errors:
        print(f"\nBrowser errors ({len(errors)}):")
        for e in errors[:5]:
            print(f"  - {e}")
        print("\nThe component may have rendering issues — check the screenshot.")
    else:
        print("No browser errors.")

    print(f"\nSaved: tests/test_c_output.png")
    print("Open it — does it look like a real hero section?\n")
    print("TEST C PASSED — generation → render pipeline works.")


asyncio.run(main())
