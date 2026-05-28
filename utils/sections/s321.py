"""Section 3.2.1 — How are the data subjects informed on the processing?"""

from __future__ import annotations
import dspy


class Sig(dspy.Signature):
    """You are a data protection expert at Deutsche Börse Group.
    Generate DPIA section 3.2.1 — data subject information.

    Start from this predefined text:
    'Data subjects are informed about the processing of their personal data through a
    dedicated privacy notice. Specifically, detailed information regarding data processing
    can be found in the Employee Privacy Notice, particularly in Sections 2.1.2 and 2.1.3.'

    Adapt it using ROPA 7.3 and ROPA 7.3.1:
    - Replace 'Employee Privacy Notice' based on inputs.
    - Replace 'Sections 2.1.2 and 2.1.3' based on inputs.
    Do NOT make assumptions. Only modify using what is explicitly in the inputs."""

    ropa_data_subject_info: str = dspy.InputField(desc="ROPA 7.3 — Type/method of information.")
    ropa_data_subject_info_description: str = dspy.InputField(desc="ROPA 7.3.1 — Detailed description.")

    adapted_paragraph: str = dspy.OutputField(
        desc="The predefined text with notice name and section references adjusted. No headings or bullets."
    )


def run(ctx: dict) -> str:
    pred = dspy.Predict(Sig)(
        ropa_data_subject_info=ctx["ropa.7.3 Information of the Data Subject"],
        ropa_data_subject_info_description=ctx["ropa.7.3.1 Description of Information"],
    )
    return pred.adapted_paragraph.strip()
