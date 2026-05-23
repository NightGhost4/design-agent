import logging
from pathlib import Path

from playwright.async_api import async_playwright

from .config import AgentConfig
from .utils import build_html_template

logger = logging.getLogger(__name__)


class RenderError(RuntimeError):
    """Raised when the browser reports uncaught JS exceptions during render."""


async def render_and_screenshot(
    config: AgentConfig,
    component_code: str,
    name: str,
    output_dir: Path | None = None,
) -> bytes:
    """Render a React/Tailwind component in a headless browser and return PNG bytes."""
    html = build_html_template(component_code)

    if output_dir is None:
        output_dir = Path("tests")
    output_dir.mkdir(parents=True, exist_ok=True)

    html_path = output_dir / f"{name}.html"
    html_path.write_text(html, encoding="utf-8")

    width, height = config.viewport_desktop

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": width, "height": height})

            errors: list[str] = []
            page.on("pageerror", lambda err: errors.append(str(err)))

            await page.goto(f"file:///{html_path.resolve()}")
            await page.wait_for_timeout(config.render_wait_ms)

            screenshot = await page.screenshot(full_page=True)
            await browser.close()
    except Exception as exc:
        raise RuntimeError(f"Playwright render failed for '{name}': {exc}") from exc

    if errors:
        msg = f"Browser errors during render of '{name}': {errors[:3]}"
        if config.raise_on_render_errors:
            raise RenderError(msg)
        logger.warning(msg)

    logger.debug("Screenshot captured: %d bytes", len(screenshot))
    return screenshot
