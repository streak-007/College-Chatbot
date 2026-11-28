"""Playwright + axe-core Stage 8 hardening E2E tests (S8-09: axe, 200% zoom, reduced motion)."""

from __future__ import annotations

import threading
from collections.abc import Iterator

import pytest
from axe_playwright_python.sync_playwright import Axe  # type: ignore[import-untyped]
from playwright.sync_api import Page
from werkzeug.serving import make_server

from app import create_app
from jcetbot.config import Settings


@pytest.fixture(scope="module")
def hardening_server_url() -> Iterator[str]:
    """Start local Flask server for Stage 8 accessibility/reflow E2E."""
    app = create_app(Settings(app_env="local", rate_limit_per_min=1000))
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


@pytest.mark.e2e
@pytest.mark.req("NFR-06")
@pytest.mark.req("FR-14")
def test_s8_09_axe_reflow_and_reduced_motion(page: Page, hardening_server_url: str) -> None:
    """S8-09: axe-core clean on / and /admin/, 200% zoom reflow (640px) & reduced-motion."""
    page.emulate_media(reduced_motion="reduce")
    for path in ("/", "/admin/"):
        page.set_viewport_size({"width": 640, "height": 480})
        page.goto(f"{hardening_server_url}{path}", wait_until="networkidle")
        overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert overflow is False, f"Horizontal overflow at 640px (200% zoom) on {path}"

        axe_res = Axe().run(page)
        serious = [
            v
            for v in axe_res.response.get("violations", [])
            if v.get("impact") in {"serious", "critical"}
        ]
        assert serious == [], f"axe violations on {path}: {serious}"
