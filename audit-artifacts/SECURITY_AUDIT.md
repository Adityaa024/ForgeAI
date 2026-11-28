# ForgeAI Independent Security Audit Report (`SECURITY_AUDIT.md`)

**Baseline Commit Audited:** `6189cf77f5f885872f49459214f6b16aeffdc8fb` (`main`)  
**Audit Date:** 2026-11-28  
**Methodology:** Static source inspection, dynamic FastAPI exploit testing, adversarial payload injection, and automated regression tests (`tests/security/test_security.py`).

---

## 1. Security Findings & Remediation Summary

| ID | Severity | Component | Finding & Observed Evidence | Remediation & Verification |
|---|---|---|---|---|
| **SEC-01** | **High** *(Fixed during audit)* | `forgeai/web/server.py` (`start_run`, `run_regression`) | `StartRunRequest.source_preset` and `RegressRequest.new_docs_preset` lacked regex validation and `.is_relative_to()` confinement. Dynamic test with `source_preset="upload_/..\..\..\data\demos\hr_policy\source"` returned **HTTP 200 OK** and launched execution against arbitrary local directories (`task-2226`). | Added `_safe_docs_preset_dir()` enforcing `[A-Za-z0-9._-]+` and `.is_relative_to()` inside `.tmp/uploads` or `DEMOS_DIR`. Verified **HTTP 400** rejection in `test_api_blocks_preset_path_traversal_and_short_citations`. |
| **SEC-02** | **Medium** *(Fixed during audit)* | `forgeai/runtime/output_validator.py`, `forgeai/evaluation/judge.py` | Unanchored substring check `did in vd or vd in did` accepted arbitrary 1-character document IDs (e.g., `{"document_id": "r"}`) as valid citations against `doc_hr_policy_real`. | Added shared `is_valid_document_ref()` requiring exact match, `doc_<id>`, or `>= 6`-character prefix match. Verified `"r"` and `""` rejected cleanly (`PASS`). |
| **SEC-03** | **Low** *(Fixed during audit)* | `forgeai/tools/public_http.py` (`public_http_get_tool`) | Outbound `httpx.Client` relied on library default redirect behavior rather than explicitly disabling redirects after `validate_public_url()`. | Set `follow_redirects=False` explicitly on `httpx.Client(timeout=timeout, follow_redirects=False)`. |
| **SEC-04** | **Medium** *(Known Operational Assumption)* | `forgeai/web/server.py` | Foundry Workbench endpoints (`/api/uploads`, `/api/runs/start`, `/api/chat`, `/api/regress`, `/api/providers/health`) assume single-tenant localhost execution and have no built-in user authentication, RBAC, or per-IP rate limiting. `await f.read()` buffers upload payloads before size check (`10 MB` cap). | Acceptable for local evaluation/demo deployment (`127.0.0.1`); must sit behind authenticated reverse proxy + streaming size limits before multi-user internet hosting. |
| **SEC-05** | **Low** *(Residual Limitation)* | `forgeai/tools/public_http.py` | DNS TOCTOU / rebinding remains theoretically possible between `socket.getaddrinfo()` in `validate_public_url()` and `httpx` socket connection unless pinned to resolved IP, mitigated substantially by strict 4-domain allowlist (`open-meteo.com`, `worldtimeapi.org`, `exchangerate-api.com`) and least-privilege `ToolGatekeeper` blocking `public_http_get` on non-weather agents. | Documented cleanly as residual risk. |
| **SEC-06** | **Informational** *(Verified Clean)* | `.env`, `.env.example`, `ProviderManager`, `AgentRunner`, `calculator.py`, `app.js` | - Zero real secrets tracked in git (`git grep` clean); `GET /api/health` and `GET /api/providers/health` strip keys.<br>- `calculator.py` uses strict AST node allowlist (blocks `__import__`, `open`, `lambda`, `2**500`).<br>- Prompt injection triggers manifest warnings, redacts `<system>` tags, and wraps docs in `<untrusted_evidence>`.<br>- UI uses DOM constructors (`createElement` / `textContent`), blocking `<script>` XSS. | Verified via all `22` tests in `tests/security/test_security.py` and Playwright E2E XSS test (`PASS`). |

---

## 2. Dependency Hygiene Snapshot

Inspected installed runtime and dev dependencies (`task-2231`): `fastapi 0.143.0`, `starlette 1.8.0`, `uvicorn 0.32.0`, `pydantic 2.13.4`, `httpx 0.28.1`, `openai 2.54.0`, `pymupdf 1.28.2`, `pypdf 4.2.0`, `pillow 11.3.0`, `pytesseract 0.3.13`, `scikit-learn 1.5.2`, `playwright 1.62.0`, `reportlab 4.4.4`. *(Note: `PyPDF2 3.0.1` is present in the global Python environment alongside modern `pypdf 4.2.0`, though `forgeai` depends only on `pypdf>=4.0` and `pymupdf>=1.24`.)*
