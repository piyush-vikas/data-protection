"""Section 3.1.4 — Are the data accurate and kept up to date?

LLM classifies each processing scenario as IAM, LOGGING, or GENERIC.
Python selects the correct fixed text block per classification.
Brackets kept verbatim — no bracket substitution.
"""

from __future__ import annotations
import dspy

_TEXT_IAM = (
    "Identity and Access Management – personal data (UserID) is sourced from Active Directory. "
    "Accordingly, the personal data processed for identity and access management within "
    "[a name of an AI-component] remains unaltered; the accuracy and currency of this data "
    "are reliant upon the quality and maintenance of the information held in Active Directory."
)

_TEXT_LOGGING = (
    "Audit Trail (Logging) – accuracy is maintained through the automatic generation of log "
    "messages, which include any relevant personal data. Additionally, the UserID is sourced "
    "directly from Active Directory, meaning the accuracy of this information is contingent "
    "upon the quality and upkeep of data within Active Directory."
)


class Sig(dspy.Signature):
    """You are a deterministic data processing engine at Deutsche Börse Group.
    Your task: classify each scenario from the provided identified_scenarios list.

    STEPS to CLASSIFY each provided scenario title:
    - Fetch the list from identified_scenarios and classify each scenario as IAM, LOGGING, or GENERIC.
    - Scenario title should be self explanatory that it is related to IAM or LOGGING, if not then classify it as GENERIC.
    - IAM: For IAM scenarios, take the fixed text block for IAM and keep the bracketed part verbatim as in the template.
    - LOGGING: For LOGGING scenarios, take the fixed text block for LOGGING and keep the bracketed part verbatim as in the template.
    - GENERIC: For scenarios that are neither IAM nor LOGGING, classify as GENERIC and output the scenario title itself as the text.
    - If multiple scenarios are classified as IAM or LOGGING, only output the text block for the first one in the list, and classify the rest as GENERIC to avoid duplication of the same text block.

    RULES:
    - Output format: '[SCENARIO TITLE] | [IAM|LOGGING|GENERIC]' — one string per scenario.
    - Scenario titles must be taken verbatim from identified_scenarios — do NOT rephrase or shorten them.
    - Output exactly one entry per scenario in identified_scenarios — no more, no less.
    - No duplicate scenarios in the output.
    - Output ONLY the classification result — no explanations."""

    identified_scenarios: str = dspy.InputField(desc="Pre-identified scenario titles, one per line. Use these as the authoritative list of scenarios to classify — do not invent additional scenarios beyond this list.")

    classified_scenarios: list[str] = dspy.OutputField(
        desc="""\
One string per unique scenario in this exact format:
'[SCENARIO TITLE] | [IAM|LOGGING|GENERIC]'
Where SCENARIO TITLE is the short noun phrase for the scenario and the label is one of IAM, LOGGING, or GENERIC."""
    )


def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        identified_scenarios="\n".join(ctx["_scenario"]),
    )

    items = pred.classified_scenarios if isinstance(pred.classified_scenarios, list) else []
    letters = "abcdefghijklmnopqrstuvwxyz"
    out = []
    seen_iam = False
    seen_logging = False

    for item in items:
        item = item.strip()
        if not item:
            continue
        if " | " in item:
            title, label = item.rsplit(" | ", 1)
            title = title.strip()
            label = label.strip().upper()
        else:
            title, label = item, "GENERIC"

        if label == "IAM":
            if seen_iam:
                continue
            seen_iam = True
            text = _TEXT_IAM
        elif label == "LOGGING":
            if seen_logging:
                continue
            seen_logging = True
            text = _TEXT_LOGGING
        else:
            text = title

        i = len(out)
        prefix = f"{letters[i]}. " if i < len(letters) else f"{i + 1}. "
        out.append(prefix + text)

    return "\n\n".join(out)
