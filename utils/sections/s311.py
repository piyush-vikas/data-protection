"""Section 3.1.1 — Are the processing purposes specified, explicit and legitimate?"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a data protection expert at Deutsche Börse Group.
    Generate DPIA section 3.1.1 — Are the processing purposes specified, explicit and legitimate?

    STEP 1 — DETERMINE LEGAL BASIS (check in this order):
    - First check DPRA 3.2: if it contains the word "Legitimate Interest" → use it as the legal basis.
    - If DPRA 3.2 does NOT contain "Legitimate Interest" → check ROPA 7.2 for the word "Legitimate Interest".
    - DPRA always takes precedence over ROPA: only fall back to ROPA 7.2 if DPRA 3.2 is empty or not usable.

    STEP 2 — DETERMINE RELEVANT LIA that needs to be processed:
    - For each identified processing scenario, find the matching LIA record by LIA Title.
    - Only include LIA records whose LIA Title matches one of the identified scenarios.
    - If the "Legitimate Interest" legal basis is found, then only output COMPLETE VERBATIM from ALL MATCHING LIA records from their LIA Part 1: Purpose Test.
    - Produce exactly one paragraph per matching LIA record.

    FALLBACK OUTPUT one paragraph:
    - If the "Legitimate Interest" legal basis is not found in the ROPA 7.2 and DPRA 3.2, then only output COMPLETE VERBATIM content of ROPA 2.1.
    - Produce exactly one paragraph.

    RULES:
    - Do NOT name source columns in the output (do not write 'ROPA 7.2', 'DPRA 3.2', etc.).
    - Do NOT explain the precedence logic in the output.
    - Use (a), (b), (c) for inline lists. Exact verbatim wording — no rephrasing of substantive content.
    - Do NOT use Markdown formatting (no **, no __, no #)."""

    ropa_processing_activity_name: str = dspy.InputField(desc="ROPA 1.1 — Name of the Processing Activity.")
    ropa_processing_activity_purpose: str = dspy.InputField(desc="ROPA 2.1 — Purpose of Personal Data Processing.")
    ropa_legal_basis: str = dspy.InputField(desc="ROPA 7.2 — Legal basis for Personal Data Processing.")
    dpra_grouped_block: str = dspy.InputField(desc="DPRA entries including DPRA Title and DPRA 3.2.")
    identified_scenarios: str = dspy.InputField(desc="Identified processing scenario titles, one per line.")
    lia_grouped_block: str = dspy.InputField(desc="LIA entries including LIA Title and LIA Part 1: Purpose Test.")

    output: list[str] = dspy.OutputField(
        desc=(
            "Each paragraph must include the COMPLETE EXACT VERBATIM content, do NOT omit any part of it. "
        )
    )


def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        ropa_processing_activity_name=ctx["ropa.1.1 Processing Activity Name"],
        ropa_processing_activity_purpose=ctx["ropa.2.1 Purpose of Personal Data Processing"],
        ropa_legal_basis=ctx["ropa.7.2 Legal Basis for Personal Data Processing"],
        dpra_grouped_block=ctx["dpra.grouped_block"],
        identified_scenarios="\n".join(ctx["_scenario"]),
        lia_grouped_block=ctx["lia.grouped_block"],
    )
    items = pred.output
    if isinstance(items, list):
        return "\n\n".join(p.strip() for p in items if p.strip())
    return str(items).strip()
