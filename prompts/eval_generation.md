# ForgeAI Stage Prompt: Stratified Evaluation Generator (v1)

Generate >=24 stratified evaluation cases directly from source document chunks across:
1. answerable (single-doc factoids & PDF table lookups)
2. multi_document (cross-file synthesis; gracefully scales to cross-section on 1-file corpora)
3. tool_required (csv_lookup, calculator, current_date when attached, with deterministic math verification)
4. ambiguous (colloquial/underspecified wording)
5. out_of_scope / missing_evidence (flagged UNSUPPORTED traps + near-domain adversarial queries)
Freeze accepted cases with SHA-256 hash prior to Iteration 0.

