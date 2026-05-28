"""Section 3.2.2 — If applicable, how is the consent of data subjects obtained? (pure Python)"""


def run(ctx: dict) -> str:
    basis = ctx["ropa.7.2 Legal Basis for Personal Data Processing"]
    other = ctx["ropa.7.2.1 Other Legal Basis for Personal Data Processing"].strip()
    if "consent of the data subject" in basis.lower():
        return f"Consent is applicable – {other}" if other else "Consent is applicable –"
    return "Consent is not applicable."
