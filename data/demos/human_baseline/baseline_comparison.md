# Factory vs. Human Baseline Comparison (Demo A — HR Policy)
- **Frozen Eval Set:** `evalset_9e95d430aa15` (`24` cases, hash `23dca7c49a2aabf5...`)

| Metric | Factory Agent | Human Hand-Crafted Baseline | Delta |
|--------|---------------|-----------------------------|-------|
| Overall Pass Rate | 100.0% | 91.7% | +8.3% |
| Answerable Fact Coverage | 100.0% | 94.4% | +5.6% |
| Citation Validity | 100.0% | 100.0% | +0.0% |
| Correct Refusal Rate | 100.0% | 100.0% | +0.0% |

## Where the Factory Wins vs. Where It Loses
- **Factory strengths:** Higher retrieval recall (`top_k=4` tuned via optimizer vs. human fixed `top_k=3`), automated Groundability Guard refusal boundaries, and Prompt Tournament selection.
- **Human strengths / Factory trade-offs:** Human baseline prompt is shorter and deterministic, whereas factory adds structured guardrails and iterative tuning overhead.