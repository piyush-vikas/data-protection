"""Section 3.2.5 — How can data subjects exercise rights to restriction and to object?

Pure Python — fixed text verbatim, all brackets kept as-is.
"""

_TEXT = (
    "When personal data is linked to Active Directory, any requests from data subjects to exercise "
    "their rights should, by default, be carried out on the data held within Active Directory. "
    "This covers personal data processed for identity and access management purposes.\n\n"
    "If personal data is processed in audit trails (logging), data subject rights can be exercised "
    "via CyberArk. Specifically, the temporary intervention IIQ role of "
    "\u2018[a name of the tool/application] \u2013 Admin\u2019, as recorded by CyberArk, enables access to "
    "personal data contained in log files and messages related to the [a name of the tool/application]. "
    "This role allows authorised users to manually search for specific pieces of personal data within "
    "these logs. However, it is not possible to tag, label, or index such data in a way that would "
    "support the exercise of the right to restriction or the right to object. As a result, these rights "
    "cannot be facilitated in this context.\n\n"
    "For personal data processed during use of the [a name of the tool/application], the AI system can "
    "identify where specific personal data is kept. The [a name/title of a relevant role] within the "
    "[a name of a relevant unit, or team] can then manually extract, adjust, or delete this data from "
    "the database. Upon request to the [a name of a relevant unit, or team], it is possible to search "
    "for specific personal data in the database, although this search cannot be performed directly "
    "through the AI tool\u2019s interface. However, it is not possible to tag, label, or index such data "
    "in a way that would support the exercise of the right to restriction or the right to object. "
    "As a result, these rights cannot be facilitated in this context."
)


def run(ctx: dict) -> str:
    return _TEXT
