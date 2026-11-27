# ForgeAI Stage Prompt: Two-Layer Groundability Guard (v1)

Verify every must_answer_topic against the retrieved corpus chunks.
Output status in {SUPPORTED, PARTIAL, UNSUPPORTED} with verbatim evidence_quotes.
Deterministic Python verifies every quote via normalized substring match; unverified quotes are downgraded to UNSUPPORTED and moved into must_refuse_topics before agent generation.

