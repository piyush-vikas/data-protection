"""Section 3.2.6 — Are the obligations of processors governed by a contract?

Depends on: ctx["_entity"] (list[str] from EntityResolver)
"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a GDPR expert at Deutsche Börse Group.
    Generate DPIA section 3.2.6 — processor obligations and contracts.

    Output a SINGLE cumulative paragraph:

    1. Fixed opening: 'Details on 3rd parties acting as a processor (or, where
       applicable, as a sub-processor) are available in Section 2.1.2. \n\n'

    2. CONTRACT SENTENCE per processor with line breaks between processors:
       'Currently, [Vendor] acts as a processor (or, where applicable, as a sub-processor),
       whereby the relationship between DBG and [Vendor] is governed by the contract
       ([Contract ID]), including the respective Data Processing Addendum.'
       Use dpra_1_15 or ropa_4_7 for Contract ID. If neither: use
       'the relevant Master Service Agreement and Data Processing Agreement'.

    3. JOINT CONTROLLERSHIP (from ropa 4.8):
       If 'Yes' → Write EXACTLY: 'Joint controllership is not applicable. In this regard,
       based on the assessment, the processing activities described in this DPIA do not
       involve joint determination of purposes and means with another party. The respective
       DBG entity acts as the sole controller for the processing.'
       If 'No' → Write EXACTLY: 'Joint controllership is applicable. In this regard,
       based on the assessment, the processing activities described in this DPIA involve
       joint determination of purposes and essential means of the respective DBG entity
       with one or more parties.'

    RULES: One paragraph total. Abbreviate long DBG lists as 'DBG'. Strip ';#ID' suffixes.
    Do NOT specify per DPRA — choose one Processor/Sub-Processor from RoPA 4.7.
    DBG and Deutsche Boerse AG are the same entity."""

    dpra_grouped_block: str = dspy.InputField(desc="DPRA entries — for entity name context.")
    entity_resolutions: str = dspy.InputField(desc="Pre-resolved entity roles (pipe-delimited, one per line).")
    ropa_4_7: str = dspy.InputField(desc="ROPA 4.7 — DPA reference / Contract IDs.")
    ropa_4_8: str = dspy.InputField(desc="ROPA 4.8 — Joint Controllership ('Yes' or 'No').")
    dpra_1_15: str = dspy.InputField(desc="DPRA 1.15 — Contract IDs.")

    processor_obligations_text: str = dspy.OutputField(
        desc="Cohesive paragraphs: opening + contract sentence(s) + joint controllership statement."
    )


def run(ctx: dict) -> str:
    pred = dspy.Predict(Sig)(
        dpra_grouped_block=ctx["dpra.grouped_block"],
        entity_resolutions="\n".join(ctx["_entity"]),
        ropa_4_7=ctx["ropa.4.7 Data Processing Agreement Reference"],
        ropa_4_8=ctx["ropa.4.8 Joint Controllership Scenario"],
        dpra_1_15=ctx["dpra.1.15"],
    )
    return pred.processor_obligations_text.strip()
