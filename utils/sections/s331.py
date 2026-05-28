"""Section 3.3.1 — How can data subjects exercise queries or complaints?"""



_TEXT = (
    "[a name of the tool/application] is registered in APMS, so any complaints or concerns should be directed to the application owner.\n\n"
    
    "Within DBG, the [a name of the tool/application] has an appointed owner, as listed in APMS (the tool appears in APMS as “[a name of the tool/application in APMS]”). In practice, further information about the AI system is typically provided by the [a name/title of a relevant role], who acts as the APMS coordinator. If a data subject wishes to submit a query or complaint, they should contact the application owner.\n\n"

    "A data subject can submit a complaint by raising a Jira ticket in accordance with the established Incident Management process.\n\n"
)


def run(ctx: dict) -> str:
    return _TEXT
