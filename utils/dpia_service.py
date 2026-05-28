import logging
from utils.llm_service import get_llm_responses

class DPIAService:
    """Generate or fetch DPIA answers for a RoPA ID (optionally filtered by DPRA IDs)."""
    def __init__(self, df):
        """Create a service bound to the current DPIA dataframe."""
        self.df = df

    def process(self, ropa_id, input_data=None, selected_dpra_ids=None):
        """
        Function will help in verifying if the DPIA data for the given RoPA ID already exists in the cached DPIA dataframe.
        If it exists, it returns the existing data without calling the LLM. 
        If it does not exist, it generates the data using the LLM (DAISY call) and returns it.
        """
        try:
            # Rule (simplified): if a DPIA row exists for this RoPA ID in the cached DPIA dataframe,
            # treat it as existing and do not call the LLM.
            if self.df is not None and not self.df.empty:
                id_col = 'connected ropa id' if 'connected ropa id' in self.df.columns else self.df.columns[0]
                row = self.df[self.df[id_col].astype(str) == str(ropa_id)]
                if not row.empty:
                    return {'status': 'existing', 'data': row.iloc[0].to_dict()}

            # Otherwise generate (regardless of whether some columns might be partially present).
            row_data = input_data.copy() if input_data else {}
            row_data.setdefault('connected ropa id', str(ropa_id))

            responses = get_llm_responses(ropa_id, selected_dpra_ids=selected_dpra_ids)
            for field, value in responses.items():
                if not row_data.get(field):
                    row_data[field] = value

            return {'status': 'generated', 'data': row_data}
        except Exception as e:
            logging.error(f"DPIAService error: {e}")
            return {'status': 'error', 'error': str(e)}
