# ForgeAI Quality Report: HR policy questions Assistant

⚠️ **Final Status: PASS_WITH_LIMITATIONS**
**Overall Score: 100.0%**
**Execution Mode:** `deterministic_offline_fallback` | **Checkpoint:** `auto_unattended`

---

## 1. Executive Verdict & Groundability
Purpose: I need an assistant that answers HR policy questions for shore staff across our leave, travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. Also tell staff their current remaining PTO balance and local office weather.
Audience: shore staff
Scope: I need an assistant that answers HR policy questions for shore staff across our leave, travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. Also tell staff their current remaining PTO balance and local office weather.
Topics checked: 6 | Supported: 4, Partially supported: 0, Unsupported (moved to refusal): 2

### ⚠️ Unsupported Requirements Flagged Before Generation
- current remaining pto balance: Requires live external/HRIS database not present in document folder (current remaining pto balance) [moved to must_refuse]
- office weather: Outside domain corpus scope — no meteorological records in documents [moved to must_refuse]

## 2. Per-Iteration Scorecard
- Eval Set: `evalset_d7ede63bdeea` (SHA-256: `9fa2fe1daa393c29...`)
- Total Frozen Cases: 24 (filtered invalid candidates: 1)
- Categories: answerable: 12, ambiguous: 3, out_of_scope: 3, missing_evidence: 3, multi_document: 3

| Iter | Overall | Fact Coverage | Grounding | Citations | Refusal | Contract | Hallucination |
|------|---------|---------------|-----------|-----------|---------|----------|---------------|
| 0 | 91.7% | 94.4% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| 1 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |

### Thresholds Check (Final Iteration)
| Metric | Score | Target | Status |
|--------|-------|--------|--------|
| Answerable Fact Coverage | 100.0% | >=85% | ✅ |
| Grounding Rate | 100.0% | >=85% | ✅ |
| Citation Validity | 100.0% | >=95% | ✅ |
| Correct Refusal Rate | 100.0% | >=90% | ✅ |
| Output Contract Validity | 100.0% | 100% | ✅ |

## 3. Surgical Critic-Optimizer Change Log (1 iterations)

### Iteration 1 (ACCEPTED ✅)
- **Diagnosis:** Dominant failure bucket: retrieval_miss (2 cases)
- **Patch Target:** `retrieval_config`
- **Patch:** Raised retrieval.top_k to 4, lowered min_score_threshold to 0.19, shifted hybrid_alpha to 0.4
- **Rationale:** Targeting retrieval_miss (2 failing cases)
- **Score Delta:** 91.7% -> 100.0%

## 4. Remaining-Failure Autopsy
- Zero remaining failures on this frozen eval set (note: small sample size caveat applies).

## 5. Pipeline Trustworthiness Audit
- Agent Model: `gemini-3.1-flash-lite-preview`
- Judge Model: `gemini-3.1-flash-lite-preview`
- Judge Independent: No — deterministic Tier-1 checks authoritative
- Retrieval: `hybrid`

### Known Limitations
- Evaluation sample size is 24 cases — interpret percentage confidence conservatively.
- Judge independence is LOW (same model/offline harness) — Tier-1 deterministic checks are authoritative.
- Executed in deterministic offline mode (no external LLM endpoint configured); extractive synthesis used.

### Prompt Tournament Winner: `Strict Extractive`

### Budget Ledger: 0 tokens, 0.43s

## 6. Tool Attachment Ledger
| Tool ID | Decision | Reason / Justification |
|---------|----------|------------------------|
| `csv_lookup` | EXCLUDED | No CSV documents present in corpus |
| `calculator` | EXCLUDED | No mathematical or numerical calculation required by brief |
| `public_http_get` | EXCLUDED | Weather/external HTTP topic was flagged as out-of-scope or unsupported |
| `current_date` | EXCLUDED | Brief does not require real-time current date lookup |