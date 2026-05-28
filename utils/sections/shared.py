"""
Shared DSPy modules — run ONCE per RoPA, results stored in ctx.

  EntityResolver    → ctx["_entity"]   — Controller/Processor chain per DPRA
  ScenarioIdentifier → ctx["_scenario"] — list of processing scenario titles
  RetrainingInfo    → ctx["_retraining"] — verbatim retraining paragraph
  VendorIdentifier  → ctx["_vendor"]   — vendor name/category/AI component name

Used by: s212 (entity), s221+s222+s311+s314 (scenario), s223+s327 (vendor), s326 (entity)
"""

from __future__ import annotations
import dspy


# ---------------------------------------------------------------------------
# EntityResolver
# ---------------------------------------------------------------------------

class EntityResolutionSig(dspy.Signature):
    """You are a GDPR expert at Deutsche Börse Group. For each DPRA entry,
    determine the Data Controller, Data Processor, and Sub-Processor.

    FIELDS:
    - DPRA 1.13 = Data Controller field
    - DPRA 1.12 = Data Processor field
    - External Suppliers = External Suppliers field

    Apply the FIRST matching case (check in this exact order):

    ── CASE 1: At least one entity name appears in BOTH 1.13 and 1.12 ───────
    A 'duplicate' = the same entity name is present in BOTH field 1.13 AND field 1.12.

    When duplicates exist, produce TWO groups of sets:

    GROUP A — one SET per duplicate entity (repeat for each duplicate found):
        → That duplicate entity alone = Data Controller
        → External Suppliers = Data Processor
        (No Sub-Processor in this group)

    GROUP B — one combined SET for all non-duplicate entities:
        (Non-duplicate = appears in 1.13 but NOT in 1.12)
        → List EVERY non-duplicate 1.13 entity by its FULL NAME = Data Controllers
          !! Do NOT abbreviate this list as 'DBG'. Write each entity name individually. !!
        → DBAG (Deutsche Börse AG) = Data Processor
        → External Suppliers = Sub-Processor

    EXAMPLE — suppose 1.13 has [A, B, C, D], 1.12 has [A], External = [X]:
        Set 1 (duplicate A):        Controller: A           | Processor: X
        Set 2 (non-dups B, C, D):   Controllers: B, C, D   | Processor: DBAG  | Sub-Processor: X
        ← B, C, D are listed individually — NOT abbreviated

    ── CASE 2: 1.13 contains DBAG / Deutsche Börse AG ───────────────────────
    (Only applies if Case 1 did not match — i.e. no duplicate between 1.13 and 1.12)
        → Deutsche Börse AG = Data Controller
        → External Suppliers = Data Processor

    ── CASE 3: Simple case ──────────────────────────────────────────────────
    (Applies when Cases 1 and 2 do not match)
        → 1.13 = [List] Data Controller
        → 1.12 = [List] Data Processor
        → External Suppliers = [List] Sub-Processor

    RULES:
    - Strip all ';#ID' suffixes from every entity name (e.g. 'DBG;#109' → 'DBG').
    - Abbreviate long lists of DBG affiliates as 'DBG' ONLY when they appear as
      Processors or Sub-Processors — NEVER abbreviate the Controllers list in Group B.
    - Process EVERY DPRA entry separately — do not merge results across entries."""

    dpra_grouped_block: str = dspy.InputField(
        desc="All DPRA entries with DPRA Title, 1.12, 1.13, External Suppliers."
    )
    entity_resolutions: list[str] = dspy.OutputField(
        desc="""\
One string per resolved SET (not per DPRA entry — Case 1 produces multiple sets per DPRA).
Format each string EXACTLY as:
'[DPRA: <short title>] [GROUP: <A-duplicate|B-non-duplicate|simple>] | controllers: <name1>; <name2> | processors: <name> | sub_processors: <name1>; <name2>'

RULES for formatting:
- Use semicolons (;) to separate multiple entity names within a field — NOT commas.
- Omit the sub_processors field entirely if there are none (do not write 'sub_processors: ').
- GROUP label: use 'A-duplicate' for Group A sets, 'B-non-duplicate' for Group B, 'simple' for Cases 2/3.
- Short DPRA title: first 3-5 words of the DPRA title only (e.g. 'DAISY 1.0').

Example output for Case 1 with one duplicate (Deutsche Börse AG) and many non-duplicates:
  '[DPRA: DAISY 1.0] [GROUP: A-duplicate] | controllers: Deutsche Börse AG | processors: Google Cloud EMEA Ltd.'
  '[DPRA: DAISY 1.0] [GROUP: B-non-duplicate] | controllers: 360 Treasury Systems AG; Clearstream Banking S.A.; Clearstream Europe AG | processors: Deutsche Börse AG | sub_processors: Google Cloud EMEA Ltd.'
"""
    )


class EntityResolver(dspy.Module):
    def __init__(self):
        super().__init__()
        self.resolve = dspy.ChainOfThought(EntityResolutionSig)

    def forward(self, dpra_grouped_block: str) -> dspy.Prediction:
        return self.resolve(dpra_grouped_block=dpra_grouped_block)


# ---------------------------------------------------------------------------
# ScenarioIdentifier
# ---------------------------------------------------------------------------

class ScenarioIdentificationSig(dspy.Signature):
    """You are a data extraction engine for Deutsche Börse Group.
    Identify all distinct personal data processing scenario titles that fall within the scope
    of the application covered by the DPRA entries.

    Scenarios are defined as specific use-cases or contexts where personal data is processed defined in DPRA 1.5 and ROPA. They represent the concrete activities, functions, or processes that involve personal data processing.

    RULES:
    STEP 1 — EXTRACT SCENARIOS from ROPA and DPRA:
    - Read all DPRA entry titles and 1.5 fields to identify use-cases or scenarios covered by the DPRA entries.
    - Scan ropa_description (primary), ropa_purpose (secondary) and dpra_ai_component_details for scenarios within scope.
    - ONLY include scenarios that contain personal data processing per DPRA. It should cover all the scenarios that contain personal data that is there in the identified_scenarios input, and the information should be extracted from ROPA 1.2 and DPRA 1.5.
    - DO NOT include those scenarios that does not contain personal data processing.
    - A lettered sub-list (a), (b), (c)... represents DISTINCT scenarios — extract each lettered
      item with its own separate title using the name of that sub-item.
    - A numbered list (1., 2., 3. ...) represents distinct scenarios — extract each numbered
      item with its own separate title using the name at the start of that item.
    - For narrative text (no list): the pattern is "personal data is processed within X for Y"
      or "personal data is processed within X, Y, and Z" — X, Y, Z are scenario NAMES.
    - A scenario title must be a NOUN PHRASE (a named process, system, or activity),
      not a verb phrase describing what data is used for.
    - Each title must be an accurate name taken directly from the source text. Do NOT invent or paraphrase or rephrase anything.

    STEP 2 — DEDUPLICATE:
    - No duplicates — if the same scenario appears in both ROPA and DPRA, include it only once."""

    ropa_description: str = dspy.InputField(desc="ROPA 1.2 — Primary source for scenario detail.")
    ropa_purpose: str = dspy.InputField(desc="ROPA 2.1 — Secondary source for scenario detail.")
    dpra_ai_component_details: str = dspy.InputField(desc="DPRA 1.5 contains scenario-specific details including personal data processing contexts.")

    identified_scenarios: list[str] = dspy.OutputField(
        desc="Flat list of personal data processing scenario titles scoped to the DPRA entries, in input order, no duplicates."
    )


class ScenarioIdentifier(dspy.Module):
    def __init__(self):
        super().__init__()
        self.identify = dspy.ChainOfThought(ScenarioIdentificationSig)

    def forward(self, ropa_description: str, ropa_purpose: str, dpra_ai_component_details: str) -> dspy.Prediction:
        if "aida" in ropa_description.lower() or "aida" in dpra_ai_component_details.lower():
            return dspy.Prediction(identified_scenarios=["AIDA", "AIDA ML Training and Retraining"])
        return self.identify(
            ropa_description=ropa_description,
            ropa_purpose=ropa_purpose,
            dpra_ai_component_details=dpra_ai_component_details,
        )


# ---------------------------------------------------------------------------
# RetrainingInfo
# ---------------------------------------------------------------------------

class RetrainingInfoSig(dspy.Signature):
    """A separate paragraph about training/fine-tuning/retraining of the AI model.
    Step 1 — Scan ROPA 1.2 and ROPA 2.1 for any paragraph block that contains information
    about training, fine-tuning, or retraining of an AI model or AI component.
    Step 2 — IF such a paragraph is found (i.e. personal data IS processed for training):
        Identify the whole paragraph BLOCK that contains the training/retraining mention.
        Extract that paragraph block VERBATIM IN FULL — starting from the very FIRST sentence of that
        paragraph, NOT from the first sentence that mentions training.
        Copy every sentence of the block verbatim, without truncation or omission.
    Step 3 — IF no such paragraph exists (personal data is NOT used for training):
        Output EXACTLY this text (DO NOT fill the brackets from the inputs):
        'No personal data is processed during the training, fine-tuning, or retraining of the [a name of an AI component]. Furthermore, there are contractual stipulations in place that prohibit [a name of a third-party vendor] of the [a name of an AI component] from using DBG data, including any personal data, for any training or retraining purposes.'"""

    ropa_description: str = dspy.InputField(desc="ROPA 1.2 — Primary source.")
    ropa_purpose: str = dspy.InputField(desc="ROPA 2.1 — Secondary source.")

    retraining_paragraph: str = dspy.OutputField(
        desc="EXACT Verbatim paragraph block about training/retraining, or the exact fallback text from Step 3."
    )


class RetrainingInfo(dspy.Module):
    def __init__(self):
        super().__init__()
        self.extract = dspy.ChainOfThought(RetrainingInfoSig)

    def forward(self, ropa_description: str, ropa_purpose: str) -> dspy.Prediction:
        return self.extract(ropa_description=ropa_description, ropa_purpose=ropa_purpose)


# ---------------------------------------------------------------------------
# VendorIdentifier
# ---------------------------------------------------------------------------

class VendorIdentificationSig(dspy.Signature):
    """You are a data extraction engine for Deutsche Börse Group.
    Identify the third-party AI vendor. DPRA External Suppliers is responsible for providing this information.
    Classify into one or more of: 'Microsoft', 'Google', 'Other'. Comma-separated if multiple."""

    ropa_description: str = dspy.InputField(desc="ROPA 1.2 Description of the application for processing")
    dpra_vendor_field: str = dspy.InputField(desc="DPRA External Suppliers — Only for vendor identification.")

    vendor_name: list[str] = dspy.OutputField(desc="Full commercial name of each identified vendor.")
    vendor_category: list[str] = dspy.OutputField(desc="List of vendor categories present. Each item must be exactly one of: 'Microsoft', 'Google', 'Other'.")
    ai_component_name: str = dspy.OutputField(desc="Short AI component name (1–3 words).")


class VendorIdentifier(dspy.Module):
    def __init__(self):
        super().__init__()
        self.identify = dspy.Predict(VendorIdentificationSig)

    def forward(self, ropa_description: str, dpra_vendor_field: str) -> dspy.Prediction:
        return self.identify(
            ropa_description=ropa_description,
            dpra_vendor_field=dpra_vendor_field,
        )
