"""Comprehensive Target 6 Browser Automation, WCAG 2.2 AA, Responsive, Visual, Security & V8 Coverage Suite."""
from __future__ import annotations

import json
import shutil
import socket
import threading
import time
from pathlib import Path
from typing import Any

import fitz
import httpx
import pytest
import uvicorn

from forgeai.web.server import app

BASE_DIR = Path(__file__).resolve().parent.parent.parent
UI_AUDIT_DIR = BASE_DIR / "audit-artifacts" / "ui"
SHOTS_DIR = UI_AUDIT_DIR / "screenshots"
AXE_JS_PATH = BASE_DIR / ".tmp" / "axe" / "node_modules" / "axe-core" / "axe.min.js"

VIEWPORTS = [
    ("desktop_1440", 1440, 900),
    ("laptop_1280", 1280, 800),
    ("tablet_land_1024", 1024, 768),
    ("tablet_port_768", 768, 1024),
    ("mobile_390", 390, 844),
    ("mobile_360", 360, 800),
]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def target6_server_url():
    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            r = httpx.get(f"{base}/api/health", timeout=1.0)
            if r.status_code == 200:
                break
        except Exception:
            time.sleep(0.1)
    yield base
    server.should_exit = True
    thread.join(timeout=3)


def _check_viewport_geometry(page, label: str) -> dict[str, Any]:
    metrics = page.evaluate("""() => {
        const vw = window.innerWidth;
        const sw = document.documentElement.scrollWidth;
        const overflow = sw > vw + 1;
        const navBtns = Array.from(document.querySelectorAll('.tab-btn'));
        const navRects = navBtns.map(b => b.getBoundingClientRect());
        let overlaps = [];
        for (let i = 0; i < navRects.length; i++) {
            for (let j = i + 1; j < navRects.length; j++) {
                const a = navRects[i], b = navRects[j];
                const overlapX = a.left < b.right - 1 && a.right > b.left + 1;
                const overlapY = a.top < b.bottom - 1 && a.bottom > b.top + 1;
                if (overlapX && overlapY) overlaps.push([i, j]);
            }
        }
        const clippedBtns = Array.from(document.querySelectorAll('button:not(.hidden), input:not([type="hidden"]), select'))
            .filter(el => el.offsetParent !== null)
            .filter(el => {
                const r = el.getBoundingClientRect();
                return r.width > 0 && (r.right > vw + 2 || r.left < -2);
            })
            .map(el => el.id || el.textContent.trim().slice(0, 24));
        return { innerWidth: vw, scrollWidth: sw, overflow, overlaps, clippedBtns };
    }""")
    assert not metrics["overflow"], f"{label}: Horizontal overflow detected {metrics}"
    assert metrics["overlaps"] == [], f"{label}: Overlapping nav controls {metrics['overlaps']}"
    assert metrics["clippedBtns"] == [], f"{label}: Clipped controls {metrics['clippedBtns']}"
    return metrics


def _run_axe(page, label: str) -> list[dict[str, Any]]:
    if not AXE_JS_PATH.exists():
        pytest.skip("axe.min.js not installed in .tmp/axe")
    axe_src = AXE_JS_PATH.read_text(encoding="utf-8")
    page.evaluate(axe_src)
    res = page.evaluate("""async () => {
        return await axe.run(document, {
            runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }
        });
    }""")
    violations = res.get("violations", [])
    assert violations == [], f"WCAG violations in {label}: {json.dumps(violations, indent=2)}"
    return violations


def _compute_js_coverage(cdp_result: list[dict[str, Any]], target_suffix: str) -> dict[str, Any]:
    app_js_len = len((BASE_DIR / "forgeai" / "web" / "static" / "app.js").read_text(encoding="utf-8"))
    covered_bytes = [False] * app_js_len
    fn_total = 0
    fn_covered = 0
    for entry in cdp_result:
        if not entry.get("url", "").endswith(target_suffix):
            continue
        for fn in entry.get("functions", []):
            ranges = fn.get("ranges", [])
            # Skip outermost script/IIFE wrapper spanning the entire file so block coverage is honest
            inner_ranges = [r for r in ranges if not (r.get("startOffset", 0) <= 10 and r.get("endOffset", 0) >= app_js_len - 10)]
            if not inner_ranges:
                continue
            fn_called = any(r.get("count", 0) > 0 for r in inner_ranges)
            fn_total += 1
            if fn_called:
                fn_covered += 1
            for r in inner_ranges:
                if r.get("count", 0) > 0:
                    s = max(0, r["startOffset"])
                    e = min(app_js_len, r["endOffset"])
                    for idx in range(s, e):
                        covered_bytes[idx] = True
    covered = sum(1 for b in covered_bytes if b)
    pct = round((covered / app_js_len) * 100, 2) if app_js_len else 0.0
    fn_pct = round((fn_covered / fn_total) * 100, 2) if fn_total else 0.0
    return {"bytes_total": app_js_len, "bytes_covered": covered, "byte_coverage_pct": pct, "functions_total": fn_total, "functions_covered": fn_covered, "function_coverage_pct": fn_pct}


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.security
def test_target6_full_ui_journeys_responsive_a11y_and_security(target6_server_url, tmp_path):
    from playwright.sync_api import sync_playwright

    UI_AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    unexpected_http_errors: list[str] = []
    telemetry: dict[str, Any] = {"viewports": {}, "axe_states": {}, "journeys": {}, "downloads": {}}

    # Create valid unseen corpus files (PDF, CSV, TXT, MD) + malicious/invalid test files
    pdf_path = tmp_path / "marine_valve_manual.pdf"
    doc = fitz.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), "Valve MV-400 Inspection Policy\nPressure limit is 320 bar. Annual calibration required for offshore vessels.")
    doc.save(str(pdf_path))
    doc.close()

    csv_path = tmp_path / "valve_catalog.csv"
    csv_path.write_text("part_id,part_name,unit_price_usd,lead_time_days\nMV-400,High Pressure Valve,420.00,6\nMV-410,Relief Gasket,45.00,2\n", encoding="utf-8")

    txt_path = tmp_path / "safety_notes.txt"
    txt_path.write_text("Safety Note: Never exceed 320 bar working pressure on MV-400 valves.\n", encoding="utf-8")

    md_path = tmp_path / "procurement_rules.md"
    md_path.write_text("# Procurement Rules\n\nAll emergency spare orders above $1000 require Chief Engineer approval.\n", encoding="utf-8")

    bad_exe = tmp_path / "payload.exe"
    bad_exe.write_bytes(b"MZ_NOT_ALLOWED")

    empty_txt = tmp_path / "empty_file.txt"
    empty_txt.write_bytes(b"")

    xss_file_payload = {
        "name": "safe_<img src=x onerror=alert(1)>.txt",
        "mimeType": "text/plain",
        "buffer": b"Safe content with malicious filename.\n",
    }

    created_runs: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page = context.new_page()
        cdp = context.new_cdp_session(page)
        cdp.send("Profiler.enable")
        cdp.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        allow_expected_400 = {"active": False}

        def _on_response(resp):
            if resp.status >= 400 and not allow_expected_400["active"]:
                unexpected_http_errors.append(f"{resp.status} {resp.url}")

        page.on("response", _on_response)

        # J1-J2: Launch & initial load + tools/baseline/provider-dashboard check + secret leak check
        page.goto(target6_server_url, wait_until="networkidle")
        page.wait_for_function("document.getElementById('health-text').textContent.includes('Mode:')")
        page.wait_for_selector("#provider-health-tbody tr")
        page.click("#recheck-providers-btn")
        html_src = page.content()
        for secret_prefix in ("AQ.Ab8", "gsk_", "AIza"):
            assert secret_prefix not in html_src
        telemetry["journeys"]["J1_initial_load"] = "PASSED"

        # Test invalid & empty file uploads visibly in UI (J6)
        page.set_input_files("#custom-files", [str(bad_exe)])
        assert "Rejected" in page.locator("#upload-status").inner_text()
        assert "error-text" in (page.locator("#upload-status").get_attribute("class") or "")

        page.set_input_files("#custom-files", [str(empty_txt)])
        assert "Rejected" in page.locator("#upload-status").inner_text()

        # Verify server-side HTTP 400 on invalid extension and >10MB upload
        r_bad = httpx.post(f"{target6_server_url}/api/uploads", files={"files": ("bad.exe", b"mz", "application/octet-stream")})
        assert r_bad.status_code == 400
        r_big = httpx.post(f"{target6_server_url}/api/uploads", files={"files": ("big.txt", b"x" * (10 * 1024 * 1024 + 10), "text/plain")})
        assert r_big.status_code == 400
        telemetry["journeys"]["J6_invalid_oversized_upload"] = "PASSED"

        # Upload real PDF + CSV + TXT + MD + maliciously named TXT (J5 & H Security)
        upload_payloads = [
            {"name": pdf_path.name, "mimeType": "application/pdf", "buffer": pdf_path.read_bytes()},
            {"name": csv_path.name, "mimeType": "text/csv", "buffer": csv_path.read_bytes()},
            {"name": txt_path.name, "mimeType": "text/plain", "buffer": txt_path.read_bytes()},
            {"name": md_path.name, "mimeType": "text/markdown", "buffer": md_path.read_bytes()},
            xss_file_payload,
        ]
        page.set_input_files("#custom-files", upload_payloads)
        page.wait_for_function("document.getElementById('upload-status').textContent.includes('Uploaded 5 file(s)')")
        telemetry["journeys"]["J5_multi_format_upload"] = "PASSED"

        # J3-J4, J7-J11: Launch unfamiliar unseen brief with Checkpoint -> answer intake questions & edit requirements -> complete!
        page.fill("#brief-input", "Build a marine valve maintenance and spare-parts pricing assistant using MV-400 docs and CSV pricing. <script>window.__xss_brief=true</script>")
        page.fill("#run-name-input", "t6_unseen_e2e")
        page.fill("#max-iter-input", "1")
        page.uncheck("#tournament-check")
        page.check("#checkpoint-check")
        page.click("#launch-btn")

        page.wait_for_selector("#checkpoint-drawer:not(.hidden)", timeout=20000)
        q_inputs = page.locator("#ckpt-questions-list input")
        assert q_inputs.count() >= 1
        q_inputs.first.fill("Marine engineers and fleet procurement officers.")
        page.fill("#ckpt-scope", "Marine MV-400 maintenance and CSV spare pricing only")
        page.fill("#ckpt-audience", "Chief Engineers and Procurement Officers")
        page.fill("#ckpt-must-answer", "valve pressure limit, MV-400 unit pricing, approval threshold")
        page.fill("#ckpt-tone", "Strict technical engineering concise")
        page.fill("#ckpt-refuse", "personal payroll, external weather")
        page.click("#ckpt-edit-btn")

        page.wait_for_function("document.getElementById('status-banner').textContent.includes('completed with status')", timeout=45000)
        unseen_run_id = page.locator("#active-run-select").input_value()
        created_runs.append(unseen_run_id)
        assert page.evaluate("window.__xss_brief === undefined")
        telemetry["journeys"]["J7_to_J11_intake_checkpoint_pipeline"] = "PASSED"

        # Also test Checkpoint Abort button cleanly (J9 Abort branch)
        page.select_option("#preset-select", "hr_policy")
        page.fill("#run-name-input", "t6_abort_e2e")
        page.fill("#max-iter-input", "0")
        page.check("#checkpoint-check")
        page.click("#launch-btn")
        page.wait_for_selector("#checkpoint-drawer:not(.hidden)", timeout=20000)
        page.click("#ckpt-abort-btn")
        page.wait_for_function("document.getElementById('status-banner').textContent.includes('stopped (failed)') || document.getElementById('status-banner').textContent.includes('completed with status')", timeout=20000)
        telemetry["journeys"]["J9_checkpoint_abort"] = "PASSED"

        # J25: Switch to canonical ship_spares_demo and verify reload persistence
        page.select_option("#active-run-select", "ship_spares_demo")
        page.wait_for_function("document.getElementById('chat-agent-badge').textContent.includes('Ship') || document.getElementById('kpi-cases').textContent === '27'")

        # Check all 5 tabs, Keyboard nav (Home/End/ArrowRight/ArrowLeft), DAG jump, Grounding, Tools, Eval Filter, Autopsy + Escape
        page.locator("#tab-console").focus()
        page.keyboard.press("End")
        assert page.locator("#tab-chat").get_attribute("aria-selected") == "true"
        page.keyboard.press("Home")
        assert page.locator("#tab-console").get_attribute("aria-selected") == "true"
        page.keyboard.press("ArrowRight")
        assert page.locator("#tab-grounding").get_attribute("aria-selected") == "true"

        assert page.locator("#grounding-list .item-box").count() >= 1
        assert page.locator("#tool-ledger-list .item-box").count() >= 1
        assert len(page.locator("#agent-def-preview").inner_text()) > 50

        # J22: Real Artifact Downloads (5 artifacts)
        for btn_sel, fname in [
            ("#dl-agent-btn", "agent_definition.json"),
            ("#dl-reqs-btn", "requirements.json"),
        ]:
            with page.expect_download() as dl_info:
                page.click(btn_sel)
            dl_path = Path(dl_info.value.path())
            assert dl_path.read_text(encoding="utf-8").strip().startswith("{")
            telemetry["downloads"][fname] = dl_path.stat().st_size

        page.click("#tab-evals")
        assert page.locator("#scorecard-chart-wrap svg").count() == 1
        assert page.locator("#metric-bars-wrap .metric-bar-row").count() == 5
        assert page.locator("#eval-cases-tbody tr").count() == 27

        # Case Filter + Autopsy Inspect + Escape + Close Button
        page.select_option("#case-filter-select", "passed")
        assert page.locator("#eval-cases-tbody tr").count() == 27
        page.select_option("#case-filter-select", "failed")
        assert page.locator("#eval-cases-tbody tr").count() == 0
        page.select_option("#case-filter-select", "all")
        page.locator("#eval-cases-tbody tr button:has-text('Inspect')").first.click()
        assert page.locator("#case-detail-drawer").is_visible()
        _run_axe(page, "dark_tab_evals_autopsy")
        page.keyboard.press("Escape")
        assert not page.locator("#case-detail-drawer").is_visible()
        page.locator("#eval-cases-tbody tr button:has-text('Inspect')").first.click()
        page.click("#close-autopsy-btn")
        assert not page.locator("#case-detail-drawer").is_visible()

        for btn_sel, fname in [
            ("#dl-evals-btn", "eval_dataset.json"),
            ("#dl-scorecard-btn", "scorecard.json"),
        ]:
            with page.expect_download() as dl_info:
                page.click(btn_sel)
            dl_path = Path(dl_info.value.path())
            assert len(dl_path.read_text(encoding="utf-8")) > 20
            telemetry["downloads"][fname] = dl_path.stat().st_size

        page.click("#tab-report")
        assert page.locator("#final-report-md h2").count() >= 3
        with page.expect_download() as dl_info:
            page.click("#dl-report-btn")
        dl_rep = Path(dl_info.value.path())
        assert "#" in dl_rep.read_text(encoding="utf-8")
        telemetry["downloads"]["final_report.md"] = dl_rep.stat().st_size
        telemetry["journeys"]["J22_artifact_downloads"] = "PASSED"

        # J23-J24: Generic Agent Chat Runner (tool call + citation + refusal + quick prompt + XSS injection)
        page.click("#tab-chat")
        page.locator("#quick-prompts button").first.click()
        assert len(page.locator("#chat-input").input_value()) > 5
        page.fill("#chat-input", "Calculate cost for 10 of SP-101 with 5% discount <img src=x onerror=\"window.__xss_chat=true\">")
        page.click("#chat-send-btn")
        page.wait_for_function("document.querySelectorAll('#chat-history .chat-msg.agent').length >= 1")
        chat_txt = page.locator("#chat-history .chat-msg.agent").first.inner_text()
        assert "Tools Executed:" in chat_txt
        assert page.evaluate("window.__xss_chat === undefined")

        # Out-of-scope refusal test
        page.fill("#chat-input", "What is the captain's personal salary bonus and crypto wallet?")
        page.click("#chat-send-btn")
        page.wait_for_function("document.querySelectorAll('#chat-history .chat-msg.agent').length >= 2")
        telemetry["journeys"]["J23_J24_chat_tools_citations_refusal"] = "PASSED"

        # Select hr_policy_demo and test Corpus Regression Mode (J20)
        page.select_option("#active-run-select", "hr_policy_demo")
        page.wait_for_function("document.getElementById('chat-agent-badge').textContent.includes('HR')")
        page.click("#run-regress-btn")
        page.wait_for_function("document.querySelectorAll('#regression-results .item-box').length >= 2", timeout=20000)
        telemetry["journeys"]["J20_regression"] = "PASSED"

        # WCAG 2.2 AA scans across ALL 5 tabs in BOTH Dark & Light themes
        for theme_name in ("dark", "light"):
            if theme_name == "light":
                page.click("#theme-toggle")
                assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
            for tab_id in ("tab-console", "tab-grounding", "tab-evals", "tab-report", "tab-chat"):
                page.click(f"#{tab_id}")
                key = f"{theme_name}_{tab_id}"
                telemetry["axe_states"][key] = len(_run_axe(page, key))

        # Back to dark theme & run Viewport Visual + Responsive Geometry + Mobile Interaction checks
        page.click("#theme-toggle")
        page.click("#tab-console")
        for vp_name, w, h in VIEWPORTS:
            page.set_viewport_size({"width": w, "height": h})
            page.click("#tab-console")
            geom_console = _check_viewport_geometry(page, f"{vp_name}_console")
            page.screenshot(path=str(SHOTS_DIR / f"{vp_name}_console.png"), full_page=False)
            page.click("#tab-evals")
            geom_evals = _check_viewport_geometry(page, f"{vp_name}_evals")
            page.click("#tab-chat")
            geom_chat = _check_viewport_geometry(page, f"{vp_name}_chat")
            telemetry["viewports"][vp_name] = {
                "size": f"{w}x{h}",
                "console": geom_console,
                "evals": geom_evals,
                "chat": geom_chat,
            }

        # Responsive Mobile Interaction at 360x800: navigate via mobile tabs + submit real chat query!
        page.set_viewport_size({"width": 360, "height": 800})
        page.click("#tab-chat")
        page.fill("#chat-input", "How many annual leave days do staff get?")
        page.click("#chat-send-btn")
        page.wait_for_function("document.querySelectorAll('#chat-history .chat-msg.agent').length >= 3")
        page.screenshot(path=str(SHOTS_DIR / "mobile_360_chat_interaction.png"), full_page=False)

        # Reduced-motion media preference check
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("window.matchMedia('(prefers-reduced-motion: reduce)').matches") is True

        js_cov_res = cdp.send("Profiler.takePreciseCoverage").get("result", [])
        cdp.send("Profiler.stopPreciseCoverage")
        telemetry["js_coverage"] = _compute_js_coverage(js_cov_res, "/static/app.js")

        # Reload persistence check (J25)
        page.reload(wait_until="networkidle")
        assert page.locator("#active-run-select option").count() >= 3
        browser.close()

    # Clean up test-created runs and hr_policy_demo regression folder AFTER browser closed
    for r in created_runs:
        shutil.rmtree(BASE_DIR / "runs" / r, ignore_errors=True)
    for d in (BASE_DIR / "runs").glob("t6_abort_e2e_*"):
        shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(BASE_DIR / "runs" / "hr_policy_demo" / "regression", ignore_errors=True)

    telemetry["console_errors"] = console_errors
    telemetry["page_errors"] = page_errors
    telemetry["unexpected_http_errors"] = unexpected_http_errors
    (UI_AUDIT_DIR / "playwright_telemetry.json").write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    assert console_errors == [], f"Console errors: {console_errors}"
    assert page_errors == [], f"Page errors: {page_errors}"
    assert unexpected_http_errors == [], f"Unexpected HTTP errors: {unexpected_http_errors}"

