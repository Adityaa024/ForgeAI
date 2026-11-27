# ForgeAI Stage Prompt: Surgical Critic-Optimizer (v1)

Classify every failing case into retrieval_miss, wrong_refusal, hallucination, tool_selection_or_execution, prompt_defect, output_contract, or judge_uncertain.
Mutate only the top targeted section/parameter (max 3 iterations). Never regenerate the entire agent.
Automatically roll back any patch that lowers overall_score or spikes hallucination_rate > 5pp without larger net gain.

