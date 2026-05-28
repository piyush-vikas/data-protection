
import logging
from typing import List, Optional

from utils.gcs_loader import DPRA_CACHE, ROPA_CACHE, LIA_CACHE, DELCON_CACHE

logging.basicConfig(level=logging.INFO)

def get_llm_responses(ropa_id, columns=None, preprocessed_data=None, selected_dpra_ids: Optional[List[str]] = None):
    """
    Delegate to the DSPy pipeline (drop-in replacement for old prompt-based approach).
    Returns a dict: {column_name: assembled_text}
    """
    from utils.dspy_pipeline import run_dspy_pipeline

    logging.info(
        "get_llm_responses → DSPy pipeline | ropa_id=%s | columns=%s | selected_dpra_ids=%s",
        ropa_id, columns, selected_dpra_ids,
    )

    if preprocessed_data is not None:
        dfs: dict = {}
        for key in ['dpra', 'lia', 'ropa', 'delcon']:
            found_key = next((k for k in preprocessed_data if key in k.lower()), None)
            dfs[key] = preprocessed_data[found_key] if found_key else None
        logging.info("Using preprocessed DataFrames (%d key(s) provided).", len(preprocessed_data))
    else:
        logging.info("Using cached DataFrames (DPRA, LIA, ROPA, DELCON).")
        dfs = {
            'dpra': DPRA_CACHE,
            'lia': LIA_CACHE,
            'ropa': ROPA_CACHE,
            'delcon': DELCON_CACHE,
        }

    return run_dspy_pipeline(ropa_id, dfs, selected_dpra_ids=selected_dpra_ids, columns=columns)
