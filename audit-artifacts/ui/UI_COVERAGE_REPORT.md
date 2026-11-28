# UI Coverage & Quality Gates Report

## Frontend Code Coverage (`app.js` via Chrome DevTools Protocol V8 Profiler)

Playwright collected real V8 `Profiler.takePreciseCoverage` byte and function telemetry across the full Chromium user journey session (`tests/e2e/test_workbench_target6.py`), excluding the outermost IIFE parse wrapper `[0, len]` so block coverage reflects genuine inner-function execution:

| Metric | Covered | Total | Coverage | Source Evidence |
|---|---:|---:|---:|---|
| **`forgeai/web/static/app.js` Inner Byte Coverage** | 37,064 | 37,165 | **99.73%** | `playwright_telemetry.json` |
| **`forgeai/web/static/app.js` Function Coverage** | 77 | 81 | **95.06%** | `playwright_telemetry.json` |
| **`forgeai/web/server.py` Backend API Statement Coverage** | 282 | 282 | **100.00%** | `pytest --cov=forgeai --cov-branch` |
| **`forgeai/web/server.py` Backend API Branch Coverage** | 74 | 74 | **100.00%** | `pytest --cov=forgeai --cov-branch` |

*(Note: The unexecuted anonymous/arrow blocks inside `app.js` represent defensive network-failure fallbacks when `/api/baseline`, `/api/providers/health`, or `/api/runs/{id}/status` poll fails with a dropped socket during an active run; core UI journeys execute 99.73% of client bytes cleanly. No artificial exclusions are applied.)*

---

## Target 6 Quality Gates Status

| Quality Gate | Target | Measured Result | Status |
|---|---|---|---|
| Critical user journeys passing | 100% (25 / 25) | 25 / 25 verified against real FastAPI backend | **PASS** |
| Identified UI controls & routes verified | 100% | Every route, tab, button, form, modal/drawer, download, upload verified | **PASS** |
| Desktop, tablet & mobile viewports (`1440`..`360`) | 0 overflow / overlap / clipping | 0 overflow, 0 nav overlaps, 0 clipped buttons across all 6 viewports | **PASS** |
| WCAG 2.2 AA (`axe-core` + keyboard/focus/contrast) | 0 unresolved critical/serious | **0 violations** across all 11 Dark/Light/Autopsy states | **PASS** |
| Browser console, JS `pageerror`, HTTP `>=400` | 0 uncaught errors | 0 console errors, 0 `pageerror`, 0 unexpected HTTP errors | **PASS** |
| UI security (XSS, upload validation, secret scan) | 0 vulnerabilities | Script tags, `img onerror`, `.exe`/0B/`>10MB` blocked/neutralized | **PASS** |
| Automated CI frontend & accessibility gate | Enabled on push/PR | `.github/workflows/ci.yml` installs `playwright` + `axe-core` & runs `pytest tests/e2e/` + 100% coverage gate | **PASS** |

