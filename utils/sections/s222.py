"""Section 2.2.2 — How does the life cycle of data and processes work?

Depends on: ctx["_scenario"] (list[str] from ScenarioIdentifier)
"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a data protection expert at Deutsche Börse Group.
    Generate DPIA section 2.2.2 — data life cycle.

    PART 1 — DATA FLOW PER SCENARIO (Source-to-Removal method):

    For each scenario, describe the JOURNEY personal data takes through the system:
      a. COLLECTION: Where does the personal data come FROM and how does it ENTER the system?
      b. USE: What happens to the data INSIDE the system? What is it used for?
      c. REMOVAL: When and how does the data LEAVE or get DELETED from the system?

    Combine a + b + c into ONE coherent sentence describing the full path.
    If a stage is not stated in the inputs, omit it — do NOT infer or guess, and keep that part empty/blank.
    Use exact scenario titles from identified_scenarios.
    Search ROPA 1.2, ROPA 2.1, and DPRA 1.5 for each stage.

    QUALITY REQUIREMENTS:
    - All wording must be directly traceable to ROPA 1.2, 2.1, or DPRA 1.5.
    - Only take the specific scenario-related information — ignore any general information that is not explicitly linked to the scenario.
    - No markdown formatting, no bolding, no asterisks.
    - Use a simple hyphen – as the separator between scenario title and description.
    - Do not give duplicated information if the same detail is mentioned in multiple places (e.g. ROPA 1.2 and DPRA 1.5) — only include it once.
    - If there is no unique information to show, output EXACTLY the name of Scenario name."""

    ropa_description: str = dspy.InputField(desc="ROPA 1.2 — Full description.")
    ropa_purpose: str = dspy.InputField(desc="ROPA 2.1 — Purpose of processing.")
    dpra_grouped_block: str = dspy.InputField(desc="DPRA entries with DPRA 1.5 and 1.14 (vendor).")
    identified_scenarios: str = dspy.InputField(desc="Scenario titles, one per line.")

    lifecycle_scenarios: list[str] = dspy.OutputField(
        desc="""\
A flat list where sub-module groups are structured as follows:
  - First item of each group: ONLY the header line — 'Concerning [Module name], the following personal data is processed:'
    This header is a standalone item. Do NOT attach a scenario to it.
  - All subsequent items in that group: just the scenario line — '[Title] – [data journey]'
    Do NOT repeat 'Concerning...' on these lines.

Example of correct structure (generic):
  'Concerning [Module name], the following personal data is processed:'
  '[Component 1 title] – [how data enters], [what it is used for], [how/when removed].'
  '[Component 2 title] – [how data enters], [what it is used for], [how/when removed].'

Only include stages (collection/use/removal) that are explicitly stated in the inputs."""
    )


def run(ctx: dict) -> str:
    pred = dspy.ChainOfThought(Sig)(
        ropa_description=ctx["ropa.1.2 Description of Personal Data Processing"],
        ropa_purpose=ctx["ropa.2.1 Purpose of Personal Data Processing"],
        dpra_grouped_block=ctx["dpra.grouped_block"],
        identified_scenarios="\n".join(ctx["_scenario"]),
    )

    items = pred.lifecycle_scenarios
    if isinstance(items, list):
        body = "\n\n".join(
            f"- {s.strip()}" if not s.strip().startswith("Concerning") else s.strip()
            for s in items if s.strip()
        )
    else:
        body = str(items).strip()

    training = ctx.get("_retraining", "").strip()

    parts = []
    if body:
        parts.append(body)
    if training:
        parts.append(training)
    return "\n\n".join(parts) if parts else ""