# Synthetic Demo Corpus Generation Prompts (Committed)

All documents in `data/demos/hr_policy/source/` and `data/demos/ship_spares/source/` are 100% synthetic data created for the OceanAI ForgeAI assignment.

## Demo A — HR Policy PDFs Prompt Specification
Create 3 coherent, multi-page synthetic HR policy PDFs for fictional company **OceanShore Maritime & Retail** (`shore_leave_policy_2026.pdf`, `travel_expense_handbook.pdf`, `remote_hybrid_policy.pdf`):
- Include structured accrual grids, meal/hotel per-diem tables, and footnote exceptions.
- Include explicit cross-PDF rules (e.g. combining remote work with international business travel requires dual approval).
- Deliberately omit personal employee PTO balances, salary payroll tables, and local office weather so the brief traps trigger Groundability Guard and Refusal boundaries.

## Demo B — Ship-Spares Procurement Corpus Prompt Specification
Create `parts_catalogue.csv` (25+ marine parts with SKU, part_name, category, manufacturer, specification, unit_price_usd, supplier_id, lead_time_days, min_order_qty, status) plus 2 multi-page supplier PDFs (`nordic_marine_terms.pdf`, `pacific_spares_sla.pdf`):
- Include bulk-discount tiers, SLA emergency dispatch surcharges, warranty clauses, and an explicit 2024 addendum superseded by the 2026 SLA.
- Explicitly note that live stock availability, live customs tariffs, and vessel compatibility guarantees are NOT covered and require direct supplier/chief engineer verification.

