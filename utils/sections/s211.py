"""Section 2.1.1 — Which is the processing under consideration?"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a deterministic data extraction engine at Deutsche Börse Group.
    Your main task is to generate the answer for the question Which is the processing under consideration?

    PROCESSING RULES:
    - Extract text verbatim from inputs. Do NOT rephrase or summarize.
    - ROPA is the primary source; DPRA enriches ONLY IF where ROPA lacks information.
    - In case of conflict between ROPA and DPRA, always use ROPA.
    - DPRA section contains multiple entries; contains information specific to different scenarios.

    QUALITY REQUIREMENTS:
    - Output must exhibit utmost precision and strict fidelity to the original wording.
    - Each paragraph must be clearly distinct — do not merge them.
    - Sensitive data protection context — no shortcuts.

    HALLUCINATION GUARDRAIL:
    - All information MUST come word-for-word from the provided inputs.
    - No rephrasing, no summarization, no interpretation under any circumstances.
    - If required information is missing from inputs, do NOT invent or infer it."""

    processing_activity_name: str = dspy.InputField(desc="Name of the processing activity from ROPA 1.1")
    processing_activity_description: str = dspy.InputField(desc="Description of the application for processing from ROPA 1.2")
    identified_scenarios: str = dspy.InputField(desc="Identified processing scenario titles, one per line.")

    dpra_info: str = dspy.InputField(
        desc="All DPRA entries: '--- DPRA ENTRY #N ---' with Title and 1.5" \
        " DPRA 1.5 contains processing descriptions that may enrich ROPA 1.2"
    )

    paragraph_1: str = dspy.OutputField(
        desc="Extract one paragraph EXACT VERBATIM from ROPA 1.2 to find the general information related to the given processing activity/application."
        "Extract only the general infomation in ONE PARAGRAPH only of the platform/tool description."
        "**IMPORTANT: DO NOT include the AI related information, training/fine-tuning/retraining information in this paragraph, even if it is present in ROPA 1.2."
        "Skip any leading bullet lists, dashes, or itemized sections that appear before the output begins."
    )
    paragraph_2: list[str] = dspy.OutputField(
        desc=(
            "One item per DPRA entry — process EVERY DPRA entry provided."
            "Format: [DPRA Title] - Extract the general platform/tool description from DPRA 1.5 — EXACT VERBATIM, word for word."
            "Compare the DPRA 1.5 general description against paragraph 1, and if duplicate information is found, only include the unique information that is not already in paragraph 1. "
            "Do NOT include personal data processing details here (that belongs in paragraph_3)."
            "Do NOT include training/fine-tuning/retraining content (that belongs in paragraph_4)."
            "Do NOT use Markdown formatting (no **, no __, no #)."
            "DEDUPLICATION: The FIRST DPRA entry always gets its full content. From the 2nd entry onwards, compare against all previous entries and output ONLY the sentences/lines not already present. If every sentence is a duplicate, output ONLY '[DPRA Title] - (same as above)'. If at least one sentence is unique, output '[DPRA Title] - ' followed by only those unique sentences verbatim."
        )
    )
    paragraph_3: list[str] = dspy.OutputField(
        desc=("""
            Concerning the personal data processing within the scenarios mentioned in the application. 
            Format: '[Scenario Name ] - personal data ([categories]) is processed for [purpose].'
            It should cover all the scenarios that contain personal data that is there in the identified_scenarios input, and the information should be extracted from ROPA 1.2 and DPRA 1.5.
            All the scenarios that are mentioned in the identified_scenarios input and contain personal data processing should be covered in this paragraph."""
        )
    )



def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        processing_activity_name=ctx["ropa.1.1 Processing Activity Name"],
        processing_activity_description=ctx["ropa.1.2 Description of Personal Data Processing"],
        dpra_info=ctx["dpra.grouped_block"],
        identified_scenarios="\n".join(ctx["_scenario"]),
    )

    name = ctx["ropa.1.1 Processing Activity Name"]
    intro = (
        f"As to the processing of personal data within {name}, "
        "applicable within the use at DBG, there are the following "
        "processing scenarios under consideration:"
    )

    def _as_numbered(items) -> str:
        if not isinstance(items, list):
            return str(items).strip()
        out = []
        for i, item in enumerate(items, 1):
            s = item.strip()
            out.append(s if s and s[0].isdigit() else f"{i}. {s}")
        return "\n\n".join(out)

    parts = [
        pred.paragraph_1.strip(),
        _as_numbered(pred.paragraph_2),
        intro + "\n\n" + "\n".join(f"- {s.strip()}" for s in pred.paragraph_3 if s.strip()),
        ctx.get("_retraining", "").strip(),
    ]
    return "\n\n".join(p for p in parts if p)
