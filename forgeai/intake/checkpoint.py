"""Human checkpoint (Stretch Goal S3) — interactive approval/edit gate before generation."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from forgeai.schemas.requirements import RequirementsDocument


class HumanCheckpointAborted(RuntimeError):
    """Raised when a human operator aborts at the checkpoint."""


class HumanCheckpoint:
    """Presents requirements & groundability summary for Approve / Edit / Abort."""

    def run(
        self,
        requirements: RequirementsDocument,
        evidence_map: dict[str, Any],
        interactive: bool = False,
        run_dir: Path | None = None,
        override_decision: Optional[dict[str, Any]] = None,
    ) -> tuple[RequirementsDocument, str]:
        """Run the human checkpoint gate.

        Returns:
            (possibly edited RequirementsDocument, checkpoint_mode string)
        """
        if override_decision is not None:
            action = str(override_decision.get("action", "approve")).lower()
            if action == "abort":
                raise HumanCheckpointAborted("Aborted by operator at human checkpoint.")
            if action == "edit":
                requirements = self._apply_edits(requirements, override_decision)
                mode = "human_edited"
            else:
                mode = "human_approved"
            requirements.approval_status = mode
            self._persist(requirements, mode, run_dir)
            return requirements, mode

        if not interactive:
            mode = "auto_unattended"
            requirements.approval_status = "auto_approved"
            self._persist(requirements, mode, run_dir)
            return requirements, mode

        print("\n" + "-" * 50)
        print("🧑 HUMAN CHECKPOINT — Review Requirements & Groundability")
        print("-" * 50)
        print(f"Purpose: {requirements.purpose}")
        print(f"Must-Answer ({len(requirements.must_answer_topics)}): {requirements.must_answer_topics}")
        print(f"Must-Refuse ({len(requirements.must_refuse_topics)}): {requirements.must_refuse_topics}")
        if requirements.unsupported_requirements:
            print("⚠️ Flagged Unsupported Requirements:")
            for u in requirements.unsupported_requirements:
                print(f"   - {u}")

        try:
            choice = input("\nAction [A]pprove / [E]dit tone or exclusions / [X] Abort (Enter=Approve): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            choice = "a"

        if choice == "x":
            raise HumanCheckpointAborted("Aborted at CLI checkpoint.")
        if choice == "e":
            new_tone = input(f"New tone (Enter to keep '{requirements.tone}'): ").strip()
            add_refuse = input("Add must-refuse topic (comma-separated, Enter to skip): ").strip()
            edits: dict[str, Any] = {}
            if new_tone:
                edits["tone"] = new_tone
            if add_refuse:
                edits["add_must_refuse"] = [x.strip() for x in add_refuse.split(",") if x.strip()]
            requirements = self._apply_edits(requirements, edits)
            mode = "human_edited"
        else:
            mode = "human_approved"

        requirements.approval_status = mode
        self._persist(requirements, mode, run_dir)
        return requirements, mode

    @staticmethod
    def _apply_edits(reqs: RequirementsDocument, edits: dict[str, Any]) -> RequirementsDocument:
        updated = reqs.model_copy(deep=True)
        if edits.get("tone"):
            updated.tone = str(edits["tone"])
        if edits.get("scope"):
            updated.scope = str(edits["scope"])
        if edits.get("audience"):
            updated.audience = str(edits["audience"])
        if edits.get("must_answer_topics") is not None:
            updated.must_answer_topics = list(edits["must_answer_topics"])
        if edits.get("must_refuse_topics") is not None:
            updated.must_refuse_topics = list(edits["must_refuse_topics"])
        if edits.get("clarifying_answers"):
            ans_map = edits["clarifying_answers"]
            for q in updated.clarifying_questions:
                if q.question_id in ans_map and str(ans_map[q.question_id]).strip():
                    q.answer = str(ans_map[q.question_id]).strip()
                    q.was_asked = True
        for extra in edits.get("add_must_refuse", []):
            if extra not in updated.must_refuse_topics:
                updated.must_refuse_topics.append(extra)
                updated.exclusions.append(extra)
        updated.version += 1
        return updated

    @staticmethod
    def _persist(reqs: RequirementsDocument, mode: str, run_dir: Path | None) -> None:
        if not run_dir:
            return
        req_dir = Path(run_dir) / "requirements"
        req_dir.mkdir(parents=True, exist_ok=True)
        (req_dir / "requirements_approved.json").write_text(
            json.dumps({"checkpoint_mode": mode, "requirements": reqs.model_dump(mode="json")}, indent=2),
            encoding="utf-8",
        )

