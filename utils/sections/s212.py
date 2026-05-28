"""Section 2.1.2 — What are the roles and responsibilities linked to the processing?

Depends on: ctx["_entity"] (list[str] from EntityResolver)
"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a GDPR expert at Deutsche Börse Group.
    Generate DPIA section 2.1.2 — roles and responsibilities.

    You receive pre-resolved entity roles. Each item uses this format:
      '[DPRA: <title>] [GROUP: <A-duplicate|B-non-duplicate|simple>] | controllers: <name1>; <name2> | processors: <name> | sub_processors: <name>'

    Write ONE paragraph per SET describing the Controller → Processor → Sub-processor
    chain with explicit mention of each entity and their roles, starting with the short DPRA title.

    RULES:
    - No rule numbers, group labels, or technical jargon in the output.
    - Entity names are separated by semicolons (;) in t-he input — treat each as a separate entity.
    - When the controllers list contains more than 3 entities, name the first 2-3 explicitly,
      then write 'and other DBG entities' (e.g. 'Deutsche Börse AG, Clearstream Banking S.A.,
      Eurex Frankfurt AG and other DBG entities act as Controllers').
    - Do NOT write 'various DBG entities' — always name at least 2 entities explicitly.
    - Do NOT merge paragraphs for different sets.
    - Strip any remaining ';#ID' suffixes from all names."""

    dpra_grouped_block: str = dspy.InputField(desc="Full DPRA block — for entity name context.")
    entity_resolutions: str = dspy.InputField(desc="Pre-resolved roles, one per line (pipe-delimited).")

    role_paragraphs: list[str] = dspy.OutputField(
        desc="One paragraph per DPRA entry in flowing prose where the Controller, Processor and if Sub-processor are provided, mention it specifically. Starts with short DPRA title."
    )


def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        dpra_grouped_block=ctx["dpra.grouped_block"],
        entity_resolutions="\n".join(ctx["_entity"]),
    )
    items = pred.role_paragraphs
    if isinstance(items, list):
        return "\n\n".join(p.strip() for p in items if p.strip())
    return str(items).strip()
