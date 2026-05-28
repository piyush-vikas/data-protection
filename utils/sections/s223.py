"""Section 2.2.3 — What are the data supporting assets?

Pure Python — no LLM call.
Vendor category already resolved by shared.VendorIdentifier → ctx["_vendor"].vendor_category.
Selects the correct fixed text block and returns it verbatim (brackets kept as-is).
"""

_MICROSOFT = (
    "The large language model (LLM) utilised by [a name of an AI component] is built upon "
    "Microsoft Azure OpenAI Service. Azure OpenAI Service is a cloud-based solution provided by "
    "Microsoft, specialising in artificial intelligence and machine learning capabilities. Azure "
    "offers the underlying infrastructure that hosts and supports the OpenAI Service. In addition "
    "to the Azure OpenAI LLM component, the solution also makes use of further elements delivered "
    "as containers, which are operated within the Azure cloud environment, namely "
    "[a name of containers].\n\n"
    "With respect to data location, all personal data processing is conducted within the boundaries "
    "of the EU for European customers. Further details regarding available regions and zones within "
    "Azure can be found at [a link/URL providing information on regions/zones where personal data "
    "is processed]."
)

_GOOGLE = (
    "The large language model (LLM) utilised by [a name of an AI component] is built upon Vertex AI. "
    "Vertex AI is a dedicated service within Google Cloud Platform (GCP) that specialises in machine "
    "learning and artificial intelligence development; viewed from another angle, GCP provides the "
    "infrastructure that hosts and supports Vertex AI. Beyond the Vertex AI LLM element, the solution "
    "also employs additional components delivered as containers, which are operated via Cloud Run.\n\n"
    "With regard to data location, all personal data processing occurs within the europe-west3 region "
    "(Frankfurt). Further information about available regions and zones, including europe-west3, can "
    "be found at https://cloud.google.com/compute/docs/regions-zones?hl=de."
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
    "With respect to data location, all personal data processing is conducted within the boundaries "
    "of the EU for European customers. Further details regarding available regions and zones within "
    "[a name of an underlying infrastructure, e.g. Azure] can be found at "
    "[a link/URL providing information on regions/zones where personal data is processed]."
)


def run(ctx: dict) -> str:
    _BLOCK_MAP = {
        "microsoft": _MICROSOFT,
        "google": _GOOGLE,
        "other": _OTHER,
    }
    categories = ctx["_vendor"].vendor_category
    blocks = []
    for category in categories:
        block = _BLOCK_MAP.get(category.strip().lower(), _OTHER)
        if block not in blocks:
            blocks.append(block)
    return "\n\n".join(blocks)