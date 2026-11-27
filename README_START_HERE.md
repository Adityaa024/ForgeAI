# ForgeAI handoff pack — start here

This pack contains three complementary files:

1. **`FORGEAI_MASTER_PROMPT.md`** — paste this into your strongest coding/agent model. It instructs the model to inspect the workspace, implement the actual product, run tests, deliver both demos, and maintain persistent handoff notes.
2. **`FORGEAI_PROJECT_CONTEXT.md`** — the durable memory of the OceanAI assignment, exact mandatory requirements, demos, stretch goals, constraints, architecture direction, and cross-model continuation rules.
3. **`FORGEAI_IMPLEMENTATION_PLAN.md`** — the engineering blueprint, modules, phases, schemas, evaluation metrics, acceptance matrix, demo approach, and live-review runbook.

## How to use with multiple AI models

- Start by uploading all three files to your strongest coding model, along with the repository/workspace.
- Tell it to execute the master prompt and implement the project, not just explain it.
- Before switching models, make sure the current model updates `docs/AI_HANDOFF.md`, `docs/DECISIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, and `docs/NEXT_MODEL_PROMPT.md` in the repository.
- Give the next model the repository plus those updated files and this handoff pack. Ask it to verify the actual files/tests before continuing.
- Do not rely on chat history alone. These files are the shared project memory; re-upload or keep them in the shared workspace when changing models.

## Important

This pack is a specification and implementation plan, not a claim that ForgeAI has already been implemented. The coding model must update the status only after verifying the actual code and test evidence.
