# UI Accessibility Report — WCAG 2.2 AA & `axe-core` Audit

## Executive Summary

- **Automated Engine:** Real `axe-core` (v4.14) executed inside headless Chromium against the running FastAPI application (`tests/e2e/test_workbench_target6.py`).
- **Rule Tags Audited:** `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`.
- **Total States Audited:** **11 full page states** (5 Dark tabs + Case Autopsy Drawer open + 5 Light tabs).
- **Final Result:** **0 violations across all 11 states** (`dark_tab-console`..`dark_tab-chat`, `dark_tab_evals_autopsy`, `light_tab-console`..`light_tab-chat`).

---

## Real Accessibility Defects Found & Fixed During Testing

Running `axe-core` across every tab and theme caught three genuine WCAG defects that were fixed and re-verified to 0 violations:

1. **WCAG 2.1 Level A (`2.5.3` `label-content-name-mismatch`, Serious):**
   - *Finding:* `#theme-toggle` had visible text `"Theme: Dark"` but `aria-label="Toggle color theme"`, so voice-control users speaking `"Theme: Dark"` could not match the accessible name.
   - *Fix:* Removed mismatched `aria-label` in `forgeai/web/static/index.html` and added semantic `aria-pressed="true/false"` updated dynamically in `app.js`.
2. **WCAG 2.1 Level A (`2.1.1` `scrollable-region-focusable`, Serious):**
   - *Finding:* Scrollable `.code-block` (`pre`), `#agent-def-preview`, `.table-wrap`, `#final-report-md`, `#baseline-comparison-view`, and `#chat-history` had `overflow: auto` without `tabindex="0"`, blocking keyboard-only scrolling.
   - *Fix:* Added `tabindex="0"`, `role="region"`, and descriptive `aria-label` attributes in `index.html` and `app.js`.
3. **WCAG 2.1 Level AA (`1.4.3` `color-contrast`, Serious):**
   - *Finding:* Light-theme `--text-muted` + `transition: background-color 0.15s, color 0.15s` on `.tab-btn` produced a `2.54:1` mid-transition contrast ratio (`#6e7989` on `#c2c5ca`) upon toggling themes; also `.btn-danger` used `#f87171` (`~2.9:1` with white text) in Dark theme.
   - *Fix:* Removed transition fade on `.tab-btn`, darkened Light `--text-muted` to `#334155`, and set `.btn-danger` to `#b91c1c` with `#ffffff` text (`6.47:1` contrast ratio).

---

## Manual Keyboard, Focus & Motion Checks

| Check | Requirement | Verification |
|---|---|---|
| Skip navigation link | `a.skip-link` jumps to `#main-content` | Verified DOM presence & visible `:focus` positioning |
| Form labelling | Every visible `input`, `select`, `textarea` (including dynamic checkpoint Q&A inputs `#ckpt-q-*`) has `<label for>` or `aria-label` | **0 unlabeled controls** (`test_workbench_e2e.py` + `test_workbench_target6.py`) |
| WAI-ARIA Tablist | `ArrowRight`, `ArrowLeft`, `Home`, `End`, roving `tabindex="0"/"-1"` & `aria-selected` | Verified in Chromium keyboard test |
| Drawer Focus & `Escape` | Case Autopsy focuses `#close-autopsy-btn`, `Escape` dismisses drawer & restores focus to opener `Inspect` button; Checkpoint drawer focuses `#ckpt-tone` | Verified in `test_workbench_target6.py` |
| Reduced Motion | `@media (prefers-reduced-motion: reduce)` | Verified with `page.emulate_media(reduced_motion="reduce")` |

## `axe-core` Scan Matrix (`playwright_telemetry.json`)

| State | Theme | Violations |
|---|---|---|
| Tab 1 Console | Dark | **0** |
| Tab 2 Groundability & Tools | Dark | **0** |
| Tab 3 Evals & Critic Loop | Dark | **0** |
| Tab 3 Case Autopsy Drawer Open | Dark | **0** |
| Tab 4 Honest Report & Baseline | Dark | **0** |
| Tab 5 Agent Chat & Regression | Dark | **0** |
| Tab 1 Console | Light | **0** |
| Tab 2 Groundability & Tools | Light | **0** |
| Tab 3 Evals & Critic Loop | Light | **0** |
| Tab 4 Honest Report & Baseline | Light | **0** |
| Tab 5 Agent Chat & Regression | Light | **0** |

