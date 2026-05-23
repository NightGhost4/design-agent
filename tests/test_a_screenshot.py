"""
Test A: Can Playwright render HTML and take a screenshot?
If this fails, nothing else matters.
"""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

from agent.config import AgentConfig

HTML = """<!DOCTYPE html>
<html>
<head>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap" rel="stylesheet">
    <style>body { font-family: 'Inter', sans-serif; margin: 0; }</style>
</head>
<body>
    <section class="min-h-screen bg-gradient-to-br from-slate-900 to-indigo-950 flex items-center justify-center">
        <div class="text-center px-8">
            <h1 class="text-5xl font-bold text-white mb-4">Screenshot Pipeline Works</h1>
            <p class="text-xl text-slate-300">If you can read this in a PNG, Playwright is good to go.</p>
            <button class="mt-8 px-8 py-3 bg-indigo-500 text-white rounded-lg text-lg font-medium
                           hover:bg-indigo-400 transition-colors">
                Test Button
            </button>
        </div>
    </section>
</body>
</html>"""


async def main():
    config = AgentConfig()
    tmp = Path("tests/test_page.html")
    tmp.write_text(HTML, encoding="utf-8")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        desktop_w, desktop_h = config.viewport_desktop
        page = await browser.new_page(viewport={"width": desktop_w, "height": desktop_h})
        await page.goto(f"file:///{tmp.resolve()}")
        await page.wait_for_timeout(config.render_wait_ms)
        await page.screenshot(path="tests/test_a_desktop.png")
        print("Saved: tests/test_a_desktop.png")

        mobile_w, mobile_h = config.viewport_mobile
        await page.set_viewport_size({"width": mobile_w, "height": mobile_h})
        await page.screenshot(path="tests/test_a_mobile.png")
        print("Saved: tests/test_a_mobile.png")

        await browser.close()

    print("\nTEST A PASSED — open the PNGs and verify they look correct.")


asyncio.run(main())
