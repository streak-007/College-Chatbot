"""Playwright + axe-core E2E tests for the JCET FAQ Chatbot UI (S3-06, S3-13, S3-14)."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from axe_playwright_python.sync_playwright import Axe  # type: ignore[import-untyped]
from playwright.sync_api import Page
from werkzeug.serving import make_server

from app import create_app
from jcetbot.config import Settings


@pytest.fixture(scope="module")
def live_server_url() -> Iterator[str]:
    """Start a local Flask server on an ephemeral port for E2E tests."""
    app = create_app(Settings(app_env="local", rate_limit_per_min=100))
    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


@pytest.mark.e2e
@pytest.mark.req("FR-01")
@pytest.mark.req("FR-05")
@pytest.mark.req("FR-14")
def test_chat_ui_flow_and_mobile_viewport(page: Page, live_server_url: str) -> None:
    """S3-13: Chip click, Enter submit, Tab focus, 320px no horizontal scroll, screenshots."""
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(live_server_url, wait_until="networkidle")

    chips = page.locator("#starter-chips .chip-btn")
    assert chips.count() >= 6

    chips.first.click()
    page.locator("#chat-log .msg-bot").first.wait_for(state="visible", timeout=5000)

    input_box = page.locator("#question-input")
    input_box.fill("When is the library open?")
    input_box.press("Enter")
    page.locator("#chat-log .msg-bot").nth(1).wait_for(state="visible", timeout=5000)
    assert "8:30 am to 6:00 pm" in page.locator("#chat-log").inner_text()

    input_box.focus()
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement && document.activeElement.id") == "send-button"

    screens_dir = Path("docs/report/screens")
    screens_dir.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(screens_dir / "stage-03-1280.png"), full_page=True)

    page.set_viewport_size({"width": 320, "height": 640})
    has_overflow = page.evaluate(
        "document.documentElement.scrollWidth > document.documentElement.clientWidth"
    )
    assert has_overflow is False
    page.screenshot(path=str(screens_dir / "stage-03-320.png"), full_page=True)


@pytest.mark.e2e
def test_chat_ui_xss_rendered_as_text_only(page: Page, live_server_url: str) -> None:
    """S3-06: XSS string in question executes no script and renders as plain text."""
    dialogs: list[str] = []
    page.on("dialog", lambda d: dialogs.append(d.message))

    page.goto(live_server_url, wait_until="networkidle")
    payload = "<script>alert('xss')</script> library"
    page.locator("#question-input").fill(payload)
    page.locator("#question-input").press("Enter")
    page.locator("#chat-log .msg-bot").first.wait_for(state="visible", timeout=5000)

    assert dialogs == []
    assert payload in page.locator("#chat-log .msg-user").first.text_content()


@pytest.mark.e2e
@pytest.mark.req("NFR-06")
def test_chat_ui_axe_accessibility(page: Page, live_server_url: str) -> None:
    """S3-14: Zero serious or critical axe-core accessibility violations."""
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(live_server_url, wait_until="networkidle")

    results = Axe().run(page)
    violations = results.response.get("violations", [])
    serious_or_critical = [v for v in violations if v.get("impact") in {"serious", "critical"}]
    assert serious_or_critical == [], f"Axe violations: {serious_or_critical}"
