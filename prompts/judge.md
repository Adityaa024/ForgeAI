# ForgeAI Stage Prompt: Hybrid Debiased Judge (v1)

Tier 1 (Authoritative Deterministic Checks): output_contract, citation_validity, retrieval_hit, refusal_gating, tool_contract, fact_coverage.
Tier 2 (Debiased LLM Audit): Markdown formatting stripped before judging to neutralize style bias; CoT reasoning emitted strictly before atomic SUPPORTED/NOT_SUPPORTED verdicts to eliminate verbosity bias; cross-family judge independence disclosed transparently.

