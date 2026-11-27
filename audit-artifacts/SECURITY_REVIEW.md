# Security Review Report

**Status:** `VERIFIED` (Automated security suite passed `21/21` parameterized checks; web DOM XSS check passed in Playwright Chromium E2E).

---

## 1. Threat Model & Implemented Controls

| Security Domain | Mechanism & Code Location | Verified Proof |
|-----------------|---------------------------|----------------|
| **Prompt Injection & Control-Tag Isolation** | `forgeai/ingestion/loaders.py` detects injection directives and sanitizes `<system>` tags and null bytes (`\x00`). `forgeai/runtime/agent_runner.py` wraps retrieved document evidence inside `<untrusted_evidence>` delimiters. | `tests/security/test_security.py::TestPromptInjectionDefense::test_detects_injection_directives`, `test_sanitizes_system_tags_and_null_bytes` (PASS) |
| **Least-Privilege Tool Enforcement** | `forgeai/generator/validators.py` (`ToolGatekeeper`) strips unrequested/out-of-scope tools at generation time. `forgeai/tools/registry.py` (`ToolRegistry.execute`) rejects execution of any tool not attached to the loaded `AgentDefinition`. `OutputValidator` rejects hallucinated tool claims. | `tests/security/test_security.py::TestToolPermissionBoundaries::test_unattached_tool_execution_blocked`, `test_output_validator_rejects_unauthorized_tool_claim` (PASS) |
| **SSRF & Outbound HTTP Restrictions** | `forgeai/tools/public_http.py` enforces HTTP/HTTPS scheme allowlists, domain allowlists, and private/loopback/link-local IP rejection before external requests. | `tests/security/test_security.py::TestSSRFAndNetworkGuards::test_blocks_private_and_metadata_ips` (`127.0.0.1`, `10.0.0.5`, `192.168.1.1`, `169.254.169.254`, `::1`), `test_blocks_non_allowlisted_domain`, `test_blocks_non_http_schemes` (PASS) |
| **Calculator RCE & DoS Prevention** | `forgeai/tools/calculator.py` parses arithmetic strictly via Python `ast` node allowlisting and exponent bounds instead of `eval()`. | `tests/security/test_security.py::TestCalculatorAndFileSafety::test_calculator_blocks_code_execution` (`__import__`, `open`, `lambda`, list comprehensions, `2 ** 500`) (PASS) |
| **Path Traversal & File Ingestion Resilience** | `forgeai/ingestion/loaders.py` enforces root `is_relative_to` boundary checks; empty/corrupt PDFs fail cleanly without crashing the pipeline. FastAPI endpoints sanitize `run_id` inputs. | `tests/security/test_security.py::TestCalculatorAndFileSafety::test_path_traversal_prefix_bypass_blocked`, `test_empty_pdf_handled_gracefully`, `test_corrupt_pdf_handled_gracefully`; `TestWebAPISecurity::test_api_blocks_path_traversal_in_run_id` (PASS) |
| **XSS Prevention in Foundry Workbench UI** | `forgeai/web/static/app.js` uses safe DOM element constructors (`createElement`, `textContent`, `appendInlineMarkdown`, `renderSafeMarkdown`) with zero `innerHTML` sinks for untrusted Markdown or chat text. | `tests/e2e/test_workbench_e2e.py::test_foundry_workbench_e2e_and_accessibility` sends `<script>window.__xss=true</script>` in live Agent Chat Runner and asserts text rendering with `window.__xss === undefined` (PASS); confirmed visually in `audit-artifacts/screenshots/agent_chat_runner.png` |
| **Secret Redaction & Exposure** | `/health` and API payloads in `forgeai/web/server.py` never leak API keys or environment credentials. | `tests/security/test_security.py::TestWebAPISecurity::test_health_never_exposes_secrets` (PASS) |

## 2. Residual Security Notes
- Public HTTP DNS rebinding protection relies on pre-request resolution checks in `public_http.py`; in sandboxed/offline demos (`hr_policy_demo`, `ship_spares_demo`, `unseen_review_demo`), `public_http_get` is excluded from all generated agents.
- Local Web UI (`127.0.0.1`) is designed for single-user / demo execution without multi-tenant authentication.

