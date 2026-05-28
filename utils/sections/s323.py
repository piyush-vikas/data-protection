"""Section 3.2.3 — How can data subjects exercise rights of access and data portability?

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
    "This role can manually search for and retrieve particular pieces of personal data within these logs.\n\n"
    "For personal data processed during use of the [a name of the tool/application], the AI system can "
    "identify where specific personal data is kept. The [a name/title of a relevant role] within the "
    "[a name of a relevant unit, or team] can then manually extract this data from the database. "
    "Upon request to the [a name of a relevant unit, or team], it is possible to locate and retrieve "
    "specific personal data from the database, although this search cannot be performed directly through "
    "the AI tool\u2019s interface. The data can be extracted, retrieved, and provided in a readable format. "
    "This process allows for the execution of data subject rights, namely the right of access and the "
    "right to data portability."
)


def run(ctx: dict) -> str:
    return _TEXT
