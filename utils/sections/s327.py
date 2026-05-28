"""Section 3.2.7 — In case of data transfer outside the EU, are data adequately protected?

Vendor detection: intersect dpra.External Suppliers ∩ ropa.4.4 Provider Non-DBG (Data Processor).
TIA check: non-empty ropa.4.4 Provider Non-DBG → WITH_TIA, else WITHOUT_TIA.
"""

_MICROSOFT = (
    "The large language model (LLM) utilised by [a name of an AI component] is built upon "
    "Microsoft Azure OpenAI Service. Azure OpenAI Service is a cloud-based solution provided by "
    "Microsoft, specialising in artificial intelligence and machine learning capabilities. Azure "
    "offers the underlying infrastructure that hosts and supports the OpenAI Service. In addition "
    "to the Azure OpenAI LLM component, the solution also makes use of further elements delivered "
    "as containers, which are operated within the Azure cloud environment, namely "
    "[a name of containers].\n\n"
)

_MICROSOFT_WITH_TIA = (
    "With respect to data location, personal data processing is conducted in [a name of a third country, i.e. non-EU country]."
)

_MICROSOFT_WITHOUT_TIA = (
    "With respect to data location, all personal data processing is conducted within the boundaries of the EU for European customers. Further details regarding available regions and zones within Azure can be found at [a link/URL providing information on regions/zones where personal data is processed]."
)

_GOOGLE = (
    "The large language model (LLM) utilised by [a name of an AI component] is built upon Vertex AI. "
    "Vertex AI is a dedicated service within Google Cloud Platform (GCP) that specialises in machine "
    "learning and artificial intelligence development; viewed from another angle, GCP provides the "
    "infrastructure that hosts and supports Vertex AI. Beyond the Vertex AI LLM element, the solution "
    "also employs additional components delivered as containers, which are operated via Cloud Run.\n\n"
)

_GOOGLE_WITH_TIA = (
    "With regard to data location, personal data processing is conducted in [a name of a third country, i.e. non-EU country]."
)

_GOOGLE_WITHOUT_TIA = (
    "With regard to data location, all personal data processing occurs within the europe-west3 region (Frankfurt). Further information about available regions and zones, including europe-west3, can be found at https://cloud.google.com/compute/docs/regions-zones?hl=de."
)

_OTHER = (
    "The large language model (LLM) utilised by [a name of an AI component] is built upon "
    "[a name of a third-party vendor providing underlying infrastructure, e.g. Microsoft] "
    "[a name of an underlying infrastructure, e.g. Azure] "
    "[a name of an AI-related service operated in an underlying infrastructure, e.g. OpenAI Service]. "
    "[a name of the underlying infrastructure, e.g. Azure] "
    "[a name of an AI-related service operated in an underlying infrastructure, e.g. OpenAI Service] "
    "is a cloud-based solution provided by [a name of a third-party vendor providing underlying "
    "infrastructure, e.g. Microsoft], specialising in artificial intelligence and machine learning "
    "capabilities. [a name of an underlying infrastructure, e.g. Azure] offers the underlying "
    "infrastructure that hosts and supports the [a name of an AI-related service operated in an "
    "underlying infrastructure, e.g. OpenAI Service]. In addition to the [a name of an underlying "
    "infrastructure, e.g. Azure] [a name of an AI-related service operated in an underlying "
    "infrastructure, e.g. OpenAI Service] LLM component, the solution also makes use of further "
    "elements delivered as containers, which are operated within the [a name of an underlying "
    "infrastructure, e.g. Azure] cloud environment, namely [a name of a container].\n\n"
)

_OTHER_WITH_TIA = (
    "With respect to data location, personal data processing is conducted in [a name of a third country, i.e. non-EU country]."
)

_OTHER_WITHOUT_TIA = (
    "With respect to data location, all personal data processing is conducted within the boundaries of the EU for European customers. Further details regarding available regions and zones within [a name of an underlying infrastructure, e.g. Azure] can be found at [a link/URL providing information on regions/zones where personal data is processed]."
)


def _parse_names(raw: str) -> list:
    """Parse SharePoint multi-lookup 'Name;#ID;#Name;#ID' into clean name list."""
    raw_parts = [p.strip().lstrip("#") for p in raw.split(";") if p.strip()]
    return [p for p in raw_parts if p and not p.isdigit()]


def _parse_dpra_suppliers(aggregated: str) -> list:
    """Extract names from aggregated DPRA block format (strips '--- DPRA ENTRY #N ---' headers)."""
    seen_lower: set = set()
    result: list = []
    for line in aggregated.splitlines():
        line = line.strip()
        if not line or line.startswith("---"):
            continue
        for name in _parse_names(line):
            if name.lower() not in seen_lower:
                seen_lower.add(name.lower())
                result.append(name)
    return result


def _detect_categories(names: list) -> list:
    seen = []
    for part in names:
        text = part.lower()
        if "microsoft" in text or "azure" in text:
            cat = "microsoft"
        elif "google" in text or "gcp" in text or "vertex" in text:
            cat = "google"
        else:
            cat = "other"
        if cat not in seen:
            seen.append(cat)
    return seen or ["other"]


def run(ctx: dict) -> str:
    _BLOCK_MAP = {
        "microsoft": (_MICROSOFT, _MICROSOFT_WITH_TIA, _MICROSOFT_WITHOUT_TIA),
        "google":    (_GOOGLE,     _GOOGLE_WITH_TIA,     _GOOGLE_WITHOUT_TIA),
        "other":     (_OTHER,      _OTHER_WITH_TIA,      _OTHER_WITHOUT_TIA),
    }
    dpra_names = _parse_dpra_suppliers(ctx.get("dpra.External Suppliers", ""))
    ropa_names = _parse_names(ctx.get("ropa.4.4 Provider Non-DBG (Data Processor)", ""))

    # Intersect: keep DPRA names that also appear in ROPA 4.4 (case-insensitive)
    ropa_lower = {n.lower() for n in ropa_names}
    common     = [n for n in dpra_names if n.lower() in ropa_lower]

    # Fall back to ropa_names alone if no intersection found
    candidates = common if common else ropa_names
    categories = _detect_categories(candidates)
    has_tia    = bool(ropa_names)  # non-empty ropa.4.4 → WITH_TIA

    blocks = []
    for cat in categories:
        main, with_tia, without_tia = _BLOCK_MAP[cat]
        blocks.append(main + (with_tia if has_tia else without_tia))
    return "\n\n".join(blocks)