import pandas as pd
from typing import Dict, List

# Note: The actual column names in the Excel files should match those expected in MAPPING_RULES.
MAPPING_RULES = {
    '2.1.1': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'dpra.Title', 'dpra.1.5'],
    '2.1.2': ['ropa.1.1 Processing Activity Name', 'ropa.4.3 Provider DBG (Data Processor)', 'ropa.4.4 Provider Non-DBG (Data Processor)', 'ropa.4.5 User DBG (Data Controller)', 'ropa.4.6 User Non-DBG (Data Controller)', 'ropa.4.8 Joint Controllership Scenario', 'dpra.Title', 'dpra.1.12', 'dpra.1.13', 'dpra.External Suppliers'],
    '2.1.3': ['dpra.Title'],
    '2.2.1': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'ropa.Categories of Personal Data', 'ropa.4.1 Categories of Internal Recipients', 'ropa.4.1.1 Other Categories of Internal Recipients', 'ropa.4.2 Categories of External Recipients', 'ropa.4.2.1 Other Categories of External Recipients', 'dpra.Title', 'dpra.1.5', 'dpra.Data Categories'],
    '2.2.2': ['ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'dpra.Title', 'dpra.1.5'],
    '2.2.3': ['ropa.1.2 Description of Personal Data Processing', 'dpra.External Suppliers'],
    '3.1.1': ['ropa.1.1 Processing Activity Name', 'ropa.2.1 Purpose of Personal Data Processing', 'dpra.Title', 'dpra.3.2', 'lia.Title', 'lia.Part 1: Purpose test'],
    '3.1.2': ['ropa.1.1 Processing Activity Name', 'ropa.7.2 Legal Basis for Personal Data Processing', 'ropa.7.2.1 Other Legal Basis for Personal Data Processing', 'dpra.Title', 'dpra.3.2'],
    '3.1.3': ['ropa.1.1 Processing Activity Name'],
    '3.1.4': ['ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'dpra.1.5'],
    '3.1.5': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'dpra.Title', 'dpra.1.5', 'delcon.Title', 'delcon.Data Categories', 'delcon.Retention Period', 'delcon.Deletion_Mechanism', 'delcon.Monitoring', 'delcon.Comment'],
    '3.2.1': ['ropa.7.3 Information of the Data Subject', 'ropa.7.3.1 Description of Information'],
    '3.2.2': ['ropa.1.1 Processing Activity Name', 'ropa.7.2 Legal Basis for Personal Data Processing', 'ropa.7.2.1 Other Legal Basis for Personal Data Processing'],
    '3.2.3': ['ropa.1.1 Processing Activity Name'],
    '3.2.4': ['ropa.1.1 Processing Activity Name'],
    '3.2.5': ['ropa.1.1 Processing Activity Name'],
    '3.2.6': ['ropa.1.1 Processing Activity Name', 'ropa.4.3 Provider DBG (Data Processor)', 'ropa.4.4 Provider Non-DBG (Data Processor)', 'ropa.4.5 User DBG (Data Controller)', 'ropa.4.6 User Non-DBG (Data Controller)', 'ropa.4.7 Data Processing Agreement Reference', 'ropa.4.8 Joint Controllership Scenario', 'dpra.Title', 'dpra.1.12', 'dpra.1.13', 'dpra.External Suppliers', 'dpra.1.15'],
    '3.2.7': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.4.4 Provider Non-DBG', 'dpra.1.14'],
    '3.3.1': ['ropa.1.1 Processing Activity Name'],
    '3.3.2': ['ropa.1.1 Processing Activity Name'],
    '3.3.3': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'ropa.3.1 Categories of Personal Data', 'ropa.4.1 Categories of Internal Recipients', 'ropa.4.1.1 Other Categories of Internal Recipients', 'ropa.4.2 Categories of External Recipients', 'dpra.Title', 'dpra.1.5', 'dpra.1.11'],
    '3.3.4': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.2.1 Purpose of Personal Data Processing', 'dpra.Title', 'dpra.1.5', 'dpra.1.14'],
    '3.3.5': ['ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'dpra.Title', 'dpra.1.5']
}


LLM_COLUMNS = [
    "2.1.1",
    "2.1.2",
    "2.1.3",
    "2.2.1",
    "2.2.2",
    "2.2.3",
    "3.1.1",
    "3.1.2",
    "3.1.3",
    "3.1.4",
    "3.1.5",
    "3.2.1",
    "3.2.2",
    "3.2.3",
    "3.2.4",
    "3.2.5",
    "3.2.6",
    "3.2.7",
    "3.3.1",
    "3.3.2",
    "3.3.3",
    "3.3.4",
    "3.3.5",
]


QUESTIONS = [
    "Which is the processing under consideration?",
    "What are the responsibilities linked to the processing?",
    "Are there standards/ certificates applicable to the processing?",
    "What are the data processed and who has access to it?",
    "How does the life cycle of data and processes work?",
    "What are the data supporting assets?",
    "Are the processing purposes specified, explicit and legitimate?",
    "What is the legal basis making the processing lawful?",
    "Are the data collected adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation')?",
    "Are the data accurate and kept up to date?",
    "What are the storage duration of the data?",
    "How are the data subjects informed on the processing?",
    "If applicable, how is the consent of data subjects obtained?",
    "How can data subjects exercise their rights of access and to data portability?",
    "How can data subjects exercise their rights to rectification and erasure?",
    "How can data subjects exercise their rights to restriction and to object?",
    "Are the obligations of the processors clearly identified and governed by a contract?",
    "In the case of data transfer outside the European Union, are the data adequately protected?",
    "How can data subjects exercise their queries or complaints related to fairness or any discriminatory or biased behavior of the processing?",
    "Is there any meaningful human review?",
    "Is there a dedicated internal responsible contact point/owner for the AI?",
    "Is there any process ensuring quality and anonymisation of training data?",
    "",
]


def _normalize_simple_id(value: object) -> str:
    """Normalize simple IDs (stringify + trim + drop trailing .0)."""
    text = str(value).strip()
    if text.endswith('.0'):
        text = text[:-2]
    return text


def _link_matches_ropa(value: object, ropa_id: str) -> bool:
    """Return True if a linkage cell value contains/matches the given RoPA ID."""
    normalized = _normalize_simple_id(value)
    target = _normalize_simple_id(ropa_id)
    if not normalized:
        return False
    if normalized == target:
        return True
    parts = [part.strip() for part in normalized.replace(';', ',').replace('|', ',').replace('/', ',').split(',') if part.strip()]
    return target in parts


def _aggregate_unique_nonempty_values(rows: pd.DataFrame, column_name: str) -> str:
    """Aggregate unique non-empty cell values from a dataframe column into a block."""
    if rows is None or rows.empty or column_name not in rows.columns:
        return ""
    seen = set()
    values: List[str] = []
    for value in rows[column_name].tolist():
        if pd.isna(value):
            continue
        text = str(value).strip()
        if not text or text.lower() == "nan":
            continue
        if text not in seen:
            seen.add(text)
            values.append(text)
    if not values:
        return ""
    entries = [f"--- DPRA ENTRY #{index + 1} ---\n{value}" for index, value in enumerate(values)]
    return "\n\n".join(entries)


def _build_dpra_grouped_block(rows: pd.DataFrame, dpra_sources: List[str]) -> str:
    """Build a grouped DPRA input block with one blank line between fields."""
    if rows is None or rows.empty or not dpra_sources:
        return ""

    label_map = {
        "dpra.Title": "DPRA Title",
        "dpra.1.12": "DPRA 1.12",
        "dpra.1.13": "DPRA 1.13",
        "dpra.1.14": "DPRA 1.14",
        "dpra.External Suppliers": "DPRA External Suppliers",
    }

    entries: List[str] = []
    for index, (_, current_row) in enumerate(rows.iterrows(), start=1):
        header = f"--- DPRA ENTRY #{index} ---"
        field_lines: List[str] = []
        for source in dpra_sources:
            value = ""
            if source in rows.columns and pd.notna(current_row[source]):
                raw_text = str(current_row[source]).strip()
                if raw_text and raw_text.lower() != "nan":
                    value = raw_text
            label = label_map.get(source, source)
            field_lines.append(f"{label}: {value}")
        entries.append(f"{header}\n" + "\n\n".join(field_lines))

    return "\n\n".join(entries)


def _build_ropa_grouped_block(ropa_sources: List[str], field_data: Dict[str, str]) -> str:
    """Build a grouped RoPA input block with one blank line between fields."""
    if not ropa_sources:
        return ""

    header = "--- ROPA INPUT ---"
    field_lines: List[str] = []
    for source in ropa_sources:
        value = str(field_data.get(source, "") or "").strip()
        field_lines.append(f"{source}: {value}")
    return f"{header}\n" + "\n\n".join(field_lines)


def _build_lia_grouped_block(rows: pd.DataFrame, lia_sources: List[str]) -> str:
    """Build a grouped LIA input block with one blank line between fields."""
    if rows is None or rows.empty or not lia_sources:
        return ""

    label_map = {
        "lia.Title": "LIA Title",
        "lia.Date": "LIA Date",
        "lia.Status": "LIA Status",
        "lia.Part 1: Purpose test": "LIA Part 1: Purpose test",
        "lia.Part 2: Necessity test": "LIA Part 2: Necessity test",
        "lia.Part 3: Balancing test": "LIA Part 3: Balancing test"
    }

    entries: List[str] = []
    for index, (_, current_row) in enumerate(rows.iterrows(), start=1):
        header = f"--- LIA ENTRY #{index} ---"
        field_lines: List[str] = []
        for source in lia_sources:
            value = ""
            if source in rows.columns and pd.notna(current_row[source]):
                raw_text = str(current_row[source]).strip()
                if raw_text and raw_text.lower() != "nan":
                    value = raw_text
            label = label_map.get(source, source)
            field_lines.append(f"{label}: {value}")
        entries.append(f"{header}\n" + "\n\n".join(field_lines))
    return "\n\n".join(entries)
