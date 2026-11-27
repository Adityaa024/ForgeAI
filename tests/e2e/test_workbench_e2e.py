"""End-to-End Playwright & WCAG Accessibility tests for the Foundry Workbench web UI."""
from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from forgeai.web.server import app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live_server_url():
    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait until server responds
    import httpx
    base = f"http://127.0.0.1:{port}"
    for _ in range(40):
        try:
            r = httpx.get(f"{base}/api/health", timeout=1.0)
            if r.status_code == 200:
                break
        except Exception:
            time.sleep(0.15)
    yield base
    server.should_exit = True
    thread.join(timeout=3)


@pytest.mark.e2e
@pytest.mark.accessibility
def test_foundry_workbench_e2e_and_accessibility(live_server_url, tmp_path):
    from playwright.sync_api import sync_playwright

    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        # Force Chromium user/temp dirs off C: drive if needed
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 860})
        page = context.new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(live_server_url, wait_until="networkidle")

        # 1. Verify Accessibility Landmarks, <html lang>, Title, and Form Labels
        assert page.evaluate("document.documentElement.lang") == "en"
        assert "Foundry Workbench" in page.title()
        assert page.locator("header[role='banner']").count() == 1
        assert page.locator("nav[role='tablist']").count() == 1
        assert page.locator("main#main-content").count() == 1
        assert page.locator("a.skip-link").count() == 1

        # Verify all visible inputs/selects/textareas have an accessible label or aria-label
        unlabeled = page.evaluate("""() => {
            const controls = Array.from(document.querySelectorAll('input, select, textarea'));
            return controls.filter(el => {
                if (el.type === 'hidden') return false;
                if (el.getAttribute('aria-label')) return false;
                if (el.id && document.querySelector(`label[for="${el.id}"]`)) return false;
                if (el.closest('label')) return false;
                return true;
            }).map(el => el.outerHTML);
        }""")
        assert unlabeled == [], f"Unlabeled form controls found: {unlabeled}"

        # 2. Verify Health & Loaded Runs, select canonical hr_policy_demo
        page.wait_for_function("document.getElementById('health-text').textContent.includes('Mode:')")
        run_options = page.locator("#active-run-select option").count()
        assert run_options >= 1
        if page.locator("#active-run-select option[value='hr_policy_demo']").count() > 0:
            page.select_option("#active-run-select", "hr_policy_demo")
            page.wait_for_function("document.getElementById('chat-agent-badge').textContent.includes('HR')")

        # 3. Verify Keyboard Navigation across Tabs (WCAG)
        tab1 = page.locator("#tab-console")
        tab1.focus()
        page.keyboard.press("ArrowRight")
        assert page.locator("#tab-grounding").get_attribute("aria-selected") == "true"
        assert page.locator("#panel-grounding").is_visible()

        # Verify Grounding & Tool Ledger populated
        assert page.locator("#grounding-list .item-box").count() >= 1
        assert page.locator("#tool-ledger-list .item-box").count() >= 1

        # 4. Tab 3: Evals & Critic Loop (SVG chart + metric bars + table + Case Autopsy Inspect)
        page.keyboard.press("ArrowRight")
        assert page.locator("#tab-evals").get_attribute("aria-selected") == "true"
        assert page.locator("#scorecard-chart-wrap svg").count() == 1
        assert page.locator("#metric-bars-wrap .metric-bar-row").count() >= 5
        assert page.locator("#eval-cases-tbody tr").count() >= 20
        page.locator("#eval-cases-tbody tr button:has-text('Inspect')").first.click()
        assert page.locator("#case-detail-drawer").is_visible()

        # 5. Tab 4: Honest Report & Baseline Comparison (Rendered safe Markdown tables & headings)
        page.locator("#tab-evals").focus()
        page.keyboard.press("ArrowRight")
        assert page.locator("#tab-report").get_attribute("aria-selected") == "true"
        assert page.locator("#final-report-md h2").count() >= 3
        assert page.locator("#final-report-md table").count() >= 1

        # Save verified UI screenshots into audit-artifacts/screenshots/
        shots_dir = Path("d:/oceanai/audit-artifacts/screenshots")
        shots_dir.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(shots_dir / "report_and_baseline.png"), full_page=False)

        # 6. Tab 5: Generic Agent Chat Runner + XSS Safety + Regression
        page.keyboard.press("ArrowRight")
        assert page.locator("#tab-chat").get_attribute("aria-selected") == "true"

        # Send a real question including XSS script tag to verify safe textContent rendering
        xss_question = "What is the annual leave entitlement? <script>window.__xss=true</script>"
        page.fill("#chat-input", xss_question)
        page.click("#chat-send-btn")
        page.wait_for_function("document.querySelectorAll('#chat-history .chat-msg.agent').length >= 1")
        assert page.evaluate("window.__xss === undefined")
        agent_msg_text = page.locator("#chat-history .chat-msg.agent").first.inner_text()
        assert "Agent [" in agent_msg_text
        page.screenshot(path=str(shots_dir / "agent_chat_runner.png"), full_page=False)

        # Trigger real Corpus Regression Mode from the UI
        page.click("#run-regress-btn")
        page.wait_for_function("document.querySelectorAll('#regression-results .item-box').length >= 2", timeout=20000)

        # 7. Theme Toggle works (Dark -> Light) & clickable DAG node navigation
        page.click("#theme-toggle")
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"

        # 8. Tab 1: Launch a real run with Human Checkpoint enabled -> Approve & Continue -> Verify completion
        page.click("#tab-console")
        page.screenshot(path=str(shots_dir / "factory_console.png"), full_page=False)
        page.locator("#pipeline-dag .dag-node").first.click()
        assert page.locator("#tab-grounding").get_attribute("aria-selected") == "true"
        page.click("#tab-console")
        page.fill("#run-name-input", "e2e_ckpt_test")
        page.fill("#max-iter-input", "1")
        page.uncheck("#tournament-check")
        page.check("#checkpoint-check")
        page.click("#launch-btn")

        # Wait for Human Checkpoint Drawer to appear and click Approve
        page.wait_for_selector("#checkpoint-drawer:not(.hidden)", timeout=20000)
        page.click("#ckpt-approve-btn")

        # Wait for run completion
        page.wait_for_function(
            "document.getElementById('status-banner').textContent.includes('completed with status')",
            timeout=45000,
        )

        browser.close()

    # Clean up test-generated e2e_ckpt_test_* directories
    import shutil
    for d in Path("d:/oceanai/runs").glob("e2e_ckpt_test_*"):
        shutil.rmtree(d, ignore_errors=True)

    assert console_errors == [], f"Console errors: {console_errors}"
    assert page_errors == [], f"Page errors: {page_errors}"
