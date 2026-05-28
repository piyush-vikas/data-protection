"""Section 2.2.1 — What are the data processed and who has access to it?

Depends on: ctx["_scenario"] (list[str] from ScenarioIdentifier)
"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a data protection expert at Deutsche Börse Group.
    Generate DPIA section 2.2.1 — What are the data processed and who has access to it?

    Use the scenarios from `identified_scenarios` exactly as given. Do NOT rename, merge, or skip any.
    Produce exactly one bullet per scenario in both output blocks.

    DATA CATEGORIES (for each scenario):
      1. Look for explicit category names that is mentioned in 'processing_activity_categories_of_personal_data' inside the scenario's description in ROPA 1.2 or DPRA 1.5.
      2. If none found, use dpra.Data Categories from the matching DPRA entry.
      Extract ONLY short formal nouns. Never extract descriptive sentences or phrases.

    RECIPIENTS (for each scenario):
      Internal: use 4.1 — Categories of Internal Recipients.
               If empty, use 4.1.1 — Other Categories of Internal Recipients.
      External: use 4.2 — Categories of External Recipients and 4.2.1 — Other Categories of External Recipients.
               If both are empty or "nan", there are no external recipients.
    - If nothing is mentioned in the Internal or External fields, keep that part empty.
      Remove any instructional text: 'Other (please specify):', 'please specify:', 'nan'."""

    processing_activity_description: str = dspy.InputField(desc="ROPA 1.2 — Full processing description.")
    processing_activity_purpose: str = dspy.InputField(desc="ROPA 2.1 — Purpose of processing.")
    processing_activity_categories_of_personal_data: str = dspy.InputField(desc="ROPA Categories of Personal Data")
    processing_activity_recipients_internal: str = dspy.InputField(desc="ROPA 4.1 — Internal recipients.")
    processing_activity_recipients_other_internal: str = dspy.InputField(desc="ROPA 4.1.1 — Other Categories of Internal Recipients")
    processing_activity_recipients_external: str = dspy.InputField(desc="ROPA 4.2 — External recipients.")
    processing_activity_recipients_other_external: str = dspy.InputField(desc="ROPA 4.2.1 — Other Categories of External Recipients")
    dpra_grouped_block: str = dspy.InputField(desc="All DPRA entries with Title, 1.5, and Data Categories.")
    identified_scenarios: str = dspy.InputField(desc="Pre-identified scenario titles, one per line.")

    data_processed_block: str = dspy.OutputField(
        desc=(
            "Exactly one bullet per scenario from identified_scenarios. Format:\n"
            "Data processed are:\n"
            "- [Scenario Title] – [data categories, comma-separated]"
        )
    )
    access_block: str = dspy.OutputField(
        desc=(
            "Exactly one bullet per scenario from identified_scenarios.\n"
            "Recipients come from: 4.1 (internal), 4.1.1 (other internal), 4.2 (external), 4.2.1 (other external). Format:\n"
            "Concerning the access to the personal data:\n"
            "- [Scenario Title] – [internal recipients][, external recipients if any]"
        )
    )


def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        processing_activity_description=ctx["ropa.1.2 Description of Personal Data Processing"],
        processing_activity_purpose=ctx["ropa.2.1 Purpose of Personal Data Processing"],
        processing_activity_categories_of_personal_data=ctx["ropa.Categories of Personal Data"],
        processing_activity_recipients_internal=ctx["ropa.4.1 Categories of Internal Recipients"],
        processing_activity_recipients_other_internal=ctx["ropa.4.1.1 Other Categories of Internal Recipients"],
        processing_activity_recipients_external=ctx["ropa.4.2 Categories of External Recipients"],
        processing_activity_recipients_other_external=ctx["ropa.4.2.1 Other Categories of External Recipients"],
        dpra_grouped_block=ctx["dpra.grouped_block"],
        identified_scenarios="\n".join(ctx["_scenario"]),
    )
    parts = [
        pred.data_processed_block.strip(),
        pred.access_block.strip(),
    ]
    return "\n\n".join(p for p in parts if p)
