# ForgeAI — Architecture Decision Log

| # | Decision | Alternatives | Chosen | Reason | Date |
|---|----------|-------------|--------|--------|------|
| 1 | Python 3.13 | 3.11, 3.12 | 3.13 | Available on system, modern features | 2026-11-27 |
| 2 | Pydantic v2 for schemas | dataclasses, attrs | Pydantic v2 | JSON serialization, validation, `empty_str_to_none` hooks | 2026-11-27 |
| 3 | Click for CLI | Typer, argparse | Click | Flexible subcommands (`run`, `chat`, `report`, `validate`, `regress`, `ui`) | 2026-11-27 |
| 4 | SQLite FTS5 BM25 + TF-IDF RRF | FAISS, ChromaDB | SQLite FTS5 + TF-IDF RRF | Zero external vector DB dependency; handles `ORDER BY bm25 ASC` & safe token escaping | 2026-11-27 |
| 5 | OpenAI-compatible + Ollama `/api/chat` + offline fallback | LangChain, cloud-only | Unified `LLMProvider` | Works offline deterministically, locally via Ollama, or hosted via OpenAI-compatible APIs | 2026-11-27 |
| 6 | PyMuPDF + `find_tables()` with pypdf fallback | pypdf-only | PyMuPDF primary + pypdf | Preserves multi-page PDF tables as Markdown pipe tables with page provenance | 2026-11-27 |
| 7 | AST-based calculator | `eval()`, sympy | AST visitor preserving `int`/`float` | Zero code execution risk while supporting `round(x, 2)` | 2026-11-27 |
| 8 | Two-phase Controller-then-Formatter + ToolGatekeeper | Combined tool+JSON call | Two-phase + Gatekeeper | Avoids Ollama #8095 tool+schema conflict and enforces least-privilege tools | 2026-11-27 |
| 9 | Foundry Workbench FastAPI UI + Streamlit companion | Streamlit-only | FastAPI + static UI + Streamlit | Full WCAG 2.1 AA accessibility, Playwright E2E testability, real interactive Human Checkpoint | 2026-11-27 |
| 10 | Local `.pytest_tmp` & `.tmp` on `D:` drive | Default `C:\...\Temp` | `D:\oceanai\.pytest_tmp` | Host `C:` drive has 0 bytes free; `D:` has 215 GB free | 2026-11-27 |
