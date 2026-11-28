# ForgeAI Quality Report: IT helpdesk assistant (new engineers)

⚠️ **Final Status: PASS_WITH_LIMITATIONS**
**Overall Score: 100.0%**
**Execution Mode:** `deterministic_offline_fallback` | **Checkpoint:** `auto_unattended`

---

## 1. Executive Verdict & Groundability
Purpose: I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.
Audience: new engineers covering laptop provisioning
Scope: I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.
Topics checked: 3 | Supported: 2, Partially supported: 0, Unsupported (moved to refusal): 1

### ⚠️ Unsupported Requirements Flagged Before Generation
- mfa setup: Insufficient lexical evidence in documents (score=0.37, token_ratio=0.00) [moved to must_refuse]

## 2. Per-Iteration Scorecard
- Eval Set: `evalset_1b3a38094c65` (SHA-256: `77a53804790842b3...`)
- Total Frozen Cases: 20 (filtered invalid candidates: 9)
- Categories: answerable: 6, out_of_scope: 5, multi_document: 2, ambiguous: 2, missing_evidence: 5

| Iter | Overall | Fact Coverage | Grounding | Citations | Refusal | Contract | Hallucination |
|------|---------|---------------|-----------|-----------|---------|----------|---------------|
| 0 | 90.0% | 90.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |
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
- **Score Delta:** 90.0% -> 100.0%

## 4. Remaining-Failure Autopsy
- Zero remaining failures on this frozen eval set (note: small sample size caveat applies).

## 5. Pipeline Trustworthiness Audit
- Agent Model: `gemini-3.1-flash-lite-preview`
- Judge Model: `gemini-3.1-flash-lite-preview`
- Judge Independent: No — deterministic Tier-1 checks authoritative
- Retrieval: `hybrid`

### Known Limitations
- Evaluation sample size is 20 cases — interpret percentage confidence conservatively.
- Judge independence is LOW (same model/offline harness) — Tier-1 deterministic checks are authoritative.
- Executed in deterministic offline mode (no external LLM endpoint configured); extractive synthesis used.

### Prompt Tournament Winner: `Strict Extractive`

### Budget Ledger: 0 tokens, 0.24s

## 6. Tool Attachment Ledger
| Tool ID | Decision | Reason / Justification |
|---------|----------|------------------------|
| `csv_lookup` | EXCLUDED | Not requested by generator |
| `calculator` | EXCLUDED | No mathematical or numerical calculation required by brief |
| `public_http_get` | EXCLUDED | Brief does not require external HTTP API or weather lookups |
| `current_date` | EXCLUDED | Brief does not require real-time current date lookup |