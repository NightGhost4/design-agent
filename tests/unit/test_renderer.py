"""Unit tests for agent.renderer.RenderError behavior."""

import logging
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agent.config import AgentConfig
from agent.renderer import RenderError, render_and_screenshot


def _make_page_mock(errors: list[str] | None = None):
    """Build an async Playwright page mock that optionally fires page errors.

    ``page.on`` must be a plain MagicMock — it is called synchronously in
    renderer.py to register the pageerror handler, so an AsyncMock would
    swallow the call and never capture the handler.
    """
    captured_handlers: list = []

    def on_side_effect(event, handler):
        if event == "pageerror":
            captured_handlers.append(handler)

    page = AsyncMock()
    page.on = MagicMock(side_effect=on_side_effect)
    page.screenshot.return_value = b"\x89PNG\r\n\x1a\n"  # minimal PNG header

    if errors:
        async def goto_side_effect(*args, **kwargs):
            for err in errors:
                for h in captured_handlers:
                    h(err)

        page.goto.side_effect = goto_side_effect

    return page


@pytest.mark.asyncio
async def test_render_error_raised_when_flag_is_true(tmp_path):
    """RenderError is raised when raise_on_render_errors=True and a page error occurs."""
    page = _make_page_mock(errors=["ReferenceError: x is not defined"])

    browser = AsyncMock()
    browser.new_page.return_value = page

    playwright_ctx = AsyncMock()
    playwright_ctx.__aenter__.return_value = playwright_ctx
    playwright_ctx.chromium.launch.return_value = browser

    config = AgentConfig(raise_on_render_errors=True)

    with patch("agent.renderer.async_playwright", return_value=playwright_ctx):
        with pytest.raises(RenderError, match="Browser errors during render"):
            await render_and_screenshot(
                config, "function App(){return null}", "test", output_dir=tmp_path
            )


@pytest.mark.asyncio
async def test_render_warning_logged_when_flag_is_false(tmp_path, caplog):
    """A warning is logged (not raised) when raise_on_render_errors=False."""
    page = _make_page_mock(errors=["TypeError: cannot read property of null"])

    browser = AsyncMock()
    browser.new_page.return_value = page

    playwright_ctx = AsyncMock()
    playwright_ctx.__aenter__.return_value = playwright_ctx
    playwright_ctx.chromium.launch.return_value = browser

    config = AgentConfig(raise_on_render_errors=False)

    with patch("agent.renderer.async_playwright", return_value=playwright_ctx):
        with caplog.at_level(logging.WARNING, logger="agent.renderer"):
            result = await render_and_screenshot(
                config, "function App(){return null}", "test", output_dir=tmp_path
            )

    assert result == b"\x89PNG\r\n\x1a\n"
    assert any("Browser errors" in r.message for r in caplog.records)


@pytest.mark.asyncio
async def test_no_error_returns_screenshot(tmp_path):
    """Clean render (no page errors) returns screenshot bytes without raising."""
    page = _make_page_mock(errors=[])

    browser = AsyncMock()
    browser.new_page.return_value = page

    playwright_ctx = AsyncMock()
    playwright_ctx.__aenter__.return_value = playwright_ctx
    playwright_ctx.chromium.launch.return_value = browser

    config = AgentConfig(raise_on_render_errors=True)

    with patch("agent.renderer.async_playwright", return_value=playwright_ctx):
        result = await render_and_screenshot(
            config, "function App(){return null}", "test", output_dir=tmp_path
        )

    assert result == b"\x89PNG\r\n\x1a\n"
