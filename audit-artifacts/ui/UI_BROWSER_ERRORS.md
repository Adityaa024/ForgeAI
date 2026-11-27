# UI Browser, Network Error & Security Inspection Report

## Runtime & Network Error Telemetry (`playwright_telemetry.json`)

| Metric | Count | Details |
|---|---|---|
| Browser `console.error` messages | **0** | Clean execution across all 25 journeys, reload, downloads & 6 viewports |
| Uncaught JS `pageerror` exceptions | **0** | Clean execution in strict-mode `app.js` |
| Unexpected HTTP `>= 400` responses | **0** | All asset loads, API reads, uploads, runs, downloads, chat & regression returned `200` (controlled `400` upload security checks tested separately via `httpx`) |

---

## Real Defects Caught & Fixed via Console / HTTP Monitoring

1. **Race on Checkpoint Abort `loadRuns()` 404 & Orphaned Folders (`server.py` / `app.js`):**
   - Browser telemetry initially caught `404 /api/runs/t6_abort_e2e_167a33` and `server.py` created orphaned folders before preset validation.
   - *Fixes:* `server.py` now validates `docs_dir.exists()` BEFORE creating `run_dir`; `app.js` `pollRun()` awaits `loadRuns()` BEFORE setting completion status banner text and stays on valid `state.currentRunId` when a run fails/aborts cleanly. Re-run confirmed **0 console errors and 0 HTTP 404s**.
2. **Malicious Multipart Filename OS Error on Windows (`server.py`):**
   - Uploading a filename containing `<script>`/`<img src=x>` characters caused `OSError [Errno 22]` on Windows NTFS when un-sanitized.
   - *Fix:* Sanitized uploaded filenames in `server.py` (`re.sub(r"[^A-Za-z0-9._-]+", "_", raw_name)`) alongside explicit `.pdf/.csv/.txt/.md` extension and `<= 10 MB` non-empty byte checks.

---

## UI Security Verification

| Attack Vector Tested | Expected Safeguard | Verified Result |
|---|---|---|
| `<script>window.__xss_brief=true</script>` in `#brief-input` | Treated purely as untrusted text via `.textContent` | `window.__xss_brief === undefined` (**PASS**) |
| `<img src=x onerror="window.__xss_chat=true">` in `#chat-input` | DOM `createElement` + `textContent`; zero `innerHTML` | `window.__xss_chat === undefined` (**PASS**) |
| Malicious filename `safe_<img src=x onerror=alert(1)>.txt` upload | Sanitized safely on backend; rendered safely in `#upload-status` | Zero execution, clean 200 save (**PASS**) |
| Unsafe `.exe`, empty, and `>10 MB` file uploads | Client `error-text` rejection + server HTTP `400` rejection | Both client & server rejected cleanly (**PASS**) |
| API key / secret leak scan on rendered DOM (`/` & `/api/health`) | Never expose `AQ.Ab8*`, `gsk_*`, `AIza*` | Zero secret patterns in DOM or JSON (**PASS**) |

