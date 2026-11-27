# ForgeAI Quality Report: Procurement assistant (vessel superintendents)

⚠️ **Final Status: PASS_WITH_LIMITATIONS**
**Overall Score: 96.3%**
**Execution Mode:** `deterministic_offline_fallback` | **Checkpoint:** `auto_unattended`

---

## 1. Executive Verdict & Groundability
Purpose: I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.
Audience: vessel superintendents
Scope: I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.
Topics checked: 4 | Supported: 3, Partially supported: 1, Unsupported (moved to refusal): 0

### ⚠️ Unsupported Requirements Flagged Before Generation
- spare parts: Partial match (score=0.28, token_ratio=0.50)

## 2. Per-Iteration Scorecard
- Eval Set: `evalset_d577569ec990` (SHA-256: `b385f3c3717f4487...`)
- Total Frozen Cases: 27 (filtered invalid candidates: 1)
- Categories: tool_required: 3, ambiguous: 3, out_of_scope: 3, multi_document: 3, answerable: 12, missing_evidence: 3

| Iter | Overall | Fact Coverage | Grounding | Citations | Refusal | Contract | Hallucination |
|------|---------|---------------|-----------|-----------|---------|----------|---------------|
| 0 | 85.2% | 88.1% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| 1 | 96.3% | 95.2% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |

### Thresholds Check (Final Iteration)
| Metric | Score | Target | Status |
|--------|-------|--------|--------|
| Answerable Fact Coverage | 95.2% | >=85% | ✅ |
| Grounding Rate | 100.0% | >=85% | ✅ |
| Citation Validity | 100.0% | >=95% | ✅ |
| Correct Refusal Rate | 100.0% | >=90% | ✅ |
| Output Contract Validity | 100.0% | 100% | ✅ |

## 3. Surgical Critic-Optimizer Change Log (1 iterations)

### Iteration 1 (ACCEPTED ✅)
- **Diagnosis:** Dominant failure bucket: retrieval_miss (3 cases)
- **Patch Target:** `retrieval_config`
- **Patch:** Raised retrieval.top_k to 4, lowered min_score_threshold to 0.19, shifted hybrid_alpha to 0.4
- **Rationale:** Targeting retrieval_miss (3 failing cases)
- **Score Delta:** 85.2% -> 96.3%

## 4. Remaining-Failure Autopsy
- **eval_9f8f6fe9af37 [prompt_defect]**: Expected sources retrieved, yet key atomic facts were omitted

### Root-Cause Autopsy

- **prompt_defect** (1 case(s)):
  Retrieved context contained relevant evidence, but key atomic facts were omitted.

**Final Overall Pass Rate: 96.3%** — reported transparently without inflation.

## 5. Pipeline Trustworthiness Audit
- Agent Model: `gpt-4o-mini`
- Judge Model: `gpt-4o-mini`
- Judge Independent: No — deterministic Tier-1 checks authoritative
- Retrieval: `hybrid`

### Known Limitations
- Evaluation sample size is 27 cases — interpret percentage confidence conservatively.
- Judge independence is LOW (same model/offline harness) — Tier-1 deterministic checks are authoritative.
- Executed in deterministic offline mode (no external LLM endpoint configured); extractive synthesis used.

### Prompt Tournament Winner: `Strict Extractive`

### Budget Ledger: 0 tokens, 3.48s

## 6. Tool Attachment Ledger
| Tool ID | Decision | Reason / Justification |
|---------|----------|------------------------|
| `csv_lookup` | ATTACHED | CSV documents present and brief requires structured catalogue lookup |
| `calculator` | ATTACHED | Brief requires arithmetic / discount / total cost calculation |
| `current_date` | ATTACHED | Brief requires current date verification for active contract validity |
| `public_http_get` | EXCLUDED | Brief does not require external HTTP API or weather lookups |