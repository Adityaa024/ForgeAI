# UI Visual Regression & Responsive Interaction Report

## Methodology

Every major page state (`Console`, `Evals Table`, `Agent Chat`) was rendered in headless Chromium across all **6 mandatory viewports**, inspected programmatically for horizontal overflow (`scrollWidth <= innerWidth + 1`), nav overlap collisions, and clipped controls (`right > innerWidth + 2`), interacted with directly at `360x800`, and visually verified via captured screenshots in `audit-artifacts/ui/screenshots/`.

---

## Real Responsive Bugs Found & Fixed During Testing

1. **Mobile Horizontal Overflow from `minmax(430px, 1fr)` (`styles.css:121`):**
   - `.grid-two` forced a `430px` minimum column width, overflowing `390px` and `360px` viewports. Fixed with `minmax(min(100%, 430px), 1fr)` plus mobile `@media (max-width: 640px)` spacing rules.
2. **Mobile Clipped Table Action Buttons (`mobile_390_evals`):**
   - Running geometry assertions at `390x844` flagged all `24` `Inspect` buttons in `.data-table` protruding past the right viewport edge (`clippedBtns`).
   - *Fix:* Added responsive mobile card stacking (`@media (max-width: 640px)`) using semantic `data-label` prefixes on `<td>` elements in `app.js` and block row cards in `styles.css`. Result: **0 clipped buttons across all 6 viewports**.

---

## 6-Viewport Geometry Matrix (`playwright_telemetry.json`)

| Viewport | Dimensions | Console (`overflow / overlaps / clipped`) | Evals (`overflow / overlaps / clipped`) | Chat (`overflow / overlaps / clipped`) | Screenshot Evidence |
|---|---|---|---|---|---|
| Desktop | `1440x900` | `false / 0 / 0` (`1440/1440`) | `false / 0 / 0` | `false / 0 / 0` | `screenshots/desktop_1440_console.png` |
| Laptop | `1280x800` | `false / 0 / 0` (`1280/1280`) | `false / 0 / 0` | `false / 0 / 0` | `screenshots/laptop_1280_console.png` |
| Tablet Landscape | `1024x768` | `false / 0 / 0` (`1024/1024`) | `false / 0 / 0` | `false / 0 / 0` | `screenshots/tablet_land_1024_console.png` |
| Tablet Portrait | `768x1024` | `false / 0 / 0` (`768/768`) | `false / 0 / 0` | `false / 0 / 0` | `screenshots/tablet_port_768_console.png` |
| Mobile | `390x844` | `false / 0 / 0` (`390/390`) | `false / 0 / 0` | `false / 0 / 0` | `screenshots/mobile_390_console.png` |
| Small Mobile | `360x800` | `false / 0 / 0` (`360/360`) | `false / 0 / 0` | `false / 0 / 0` | `screenshots/mobile_360_console.png` |

## Mobile Interactive Verification (`360x800`)

- Switched to `#tab-chat` at `360x800`, typed a live HR policy question into `#chat-input`, submitted via `#chat-send-btn`, verified stacked citation chips and full-width button rendering (`screenshots/mobile_360_chat_interaction.png`).
- Verified visually (`desktop_1440_console.png`, `mobile_360_chat_interaction.png`): clean dark Foundry Workbench grid, readable contrast, non-truncated citations, zero clipping.

