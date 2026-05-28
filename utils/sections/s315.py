"""Section 3.1.5 — What are the storage duration of the data?

Single-step LLM process:
  ChainOfThought (Sig) — generates prose output directly from delcon_rows_block.
"""

from __future__ import annotations
import dspy


# ---------------------------------------------------------------------------
# Prose generator
# ---------------------------------------------------------------------------

class Sig(dspy.Signature):
    """You are a data protection expert at Deutsche Börse Group.
    Generate DPIA section 3.1.5 — storage duration and deletion.

    For each identified processing scenario, find the matching Deletion Concept record
    by Title and synthesise flowing prose covering:
    Data Categories, Retention Period, Starting_Point + Comment_Starting_Point,
    Deletion_Mechanism + Frequency + Monitoring + Comment.

    Only include Deletion Concept records whose Title matches one of the identified scenarios.

    FALLBACK: If delcon_rows_block is empty or a scenario has no matching record,
    output exactly:
    'The specific storage duration, deletion mechanism, and evidence for subsequent
    deletion are missing from the Deletion Record and require consultation with the
    business owner.'"""

    ropa_processing_activity_name: str = dspy.InputField(desc="ROPA 1.1 — Activity name.")
    identified_scenarios: str = dspy.InputField(desc="Identified processing scenario titles, one per line.")
    delcon_rows_block: str = dspy.InputField(
        desc="All Deletion Concept records for this RoPA. Each record ends with '---'."
    )

    storage_scenarios: list[str] = dspy.OutputField(
        desc="One string per Deletion Concept record: '[Title] –\\n[synthesised prose]'."
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        ropa_processing_activity_name=ctx["ropa.1.1 Processing Activity Name"],
        identified_scenarios="\n".join(ctx["_scenario"]),
        delcon_rows_block=ctx["delcon_rows_block"],
    )

    intro = "As to the storage and subsequent deletion of personal data:"
    items = pred.storage_scenarios
    if isinstance(items, list):
        body = "\n\n".join(s.strip() for s in items if s.strip())
    else:
        body = str(items).strip()
    return f"{intro}\n\n{body}" if body else intro
