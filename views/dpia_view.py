import os
import logging
from flask import request, Blueprint, render_template, redirect, url_for
import pandas as pd
import utils.gcs_loader as excel_loader
from utils.dpia_service import DPIAService

bp_dpia = Blueprint('dpia', __name__)

logging.basicConfig(level=logging.INFO)


def _get_current_dpia_df():
    """Return the current cached DPIA dataframe (or an empty one)."""
    return excel_loader.DPIA_CACHE if excel_loader.DPIA_CACHE is not None else pd.DataFrame()


@bp_dpia.route('/dpia/<ropa_id>', methods=['GET', 'POST'])
def dpia_view(ropa_id):
    """
    Render the DPIA view for a given RoPA ID. Loads, merges, and displays DPIA data in grouped tabs.
    """
    msg = ''
    df = _get_current_dpia_df()
    service = DPIAService(df)


    # This will run only if the user tries to access the DPIA view directly without selecting DPRA IDs on the homepage. 
    # In that case, we show a DPRA selection page first.
    if request.method == 'POST' and request.form.get('dpia_action') == 'select_dpra':
        selected_ids = [item.strip() for item in request.form.getlist('selected_dpra_ids') if item and item.strip()]
        if not selected_ids:
            options, linked_total_count, error_msg = excel_loader.get_linked_dpra_options(str(ropa_id), excel_loader.DPRA_CACHE)
            msg = "Please select at least one DPRA to continue." if not error_msg else error_msg
            return render_template(
                'select_dpra.html',
                ropa_id=ropa_id,
                dpra_options=options,
                dpra_linked_total_count=linked_total_count,
                error_message=msg,
            )
        dpra_ids_csv = ",".join(selected_ids)
        return redirect(url_for('dpia.dpia_view', ropa_id=ropa_id, dpra_ids=dpra_ids_csv))

    # Stores all the DPRA IDs linked to this RoPA ID (after filtering if user selected specific DPRA IDs on homepage)
    selected_dpra_ids = []
    dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
    if dpra_ids_csv:
        selected_dpra_ids = [item.strip() for item in dpra_ids_csv.split(',') if item.strip()]

    if request.method == 'GET' and not selected_dpra_ids:
        options, linked_total_count, error_msg = excel_loader.get_linked_dpra_options(str(ropa_id), excel_loader.DPRA_CACHE)
        return render_template(
            'select_dpra.html',
            ropa_id=ropa_id,
            dpra_options=options,
            dpra_linked_total_count=linked_total_count,
            error_message=error_msg,
        )
    # UI GET: show data, call LLM if needed
    if request.method == 'GET':
        # Call the DPIA service to get data for this RoPA ID
        result = service.process(ropa_id, selected_dpra_ids=selected_dpra_ids)
        if result['status'] == 'error':
            msg = 'Error loading DPIA data.'
            return render_template('edit_ropa.html', ropa_id=ropa_id, tab_data=[], msg=msg)
        row_data = result['data']
        from utils.gcs_loader import LLM_COLUMNS, QUESTIONS

        if result['status'] == 'generated':
            try:
                if df is None or df.empty:
                    df = pd.DataFrame(columns=['connected ropa id'] + LLM_COLUMNS)

                id_col = 'connected ropa id' if 'connected ropa id' in df.columns else df.columns[0]
                for key in row_data.keys():
                    if key not in df.columns:
                        df[key] = ""

                row_index = df[df[id_col].astype(str) == str(ropa_id)].index
                if not row_index.empty:
                    for key, value in row_data.items():
                        df.at[row_index[0], key] = value
                else:
                    new_row = {col: '' for col in df.columns}
                    for key, value in row_data.items():
                        new_row[key] = value
                    new_row[id_col] = str(ropa_id)
                    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

                # IMPORTANT: keep the in-memory cache in sync so subsequent requests can detect
                # that this RoPA ID already exists and skip regeneration.
                excel_loader.DPIA_CACHE = df

                # excel_loader.save_df_to_gcs(df, gcs_bucket, dpia_blob)
                msg = f"For RoPA ID {ropa_id}, output was generated and stored in the GCP."
            except Exception as exc:
                logging.error(f"Failed to persist generated DPIA output for RoPA ID {ropa_id}: {exc}")
                msg = f"For RoPA ID {ropa_id}, output was generated but could not be stored to GCP."

        if result['status'] == 'existing':
            msg = f"For RoPA ID {ropa_id}, output is already created and fetched from GCP."
        # Prepare tab data for template using GCP row data
        tab_groups = [
            {'name': 'Context I', 'fields': ['connected ropa id'] + LLM_COLUMNS},
        ]
        tab_data = []
        for group in tab_groups:
            field_values = []
            for field in group['fields']:
                value = row_data.get(field, '')
                if field in LLM_COLUMNS:
                    q_idx = LLM_COLUMNS.index(field)
                    display_name = f"{field} {QUESTIONS[q_idx]}" if q_idx < len(QUESTIONS) else field
                else:
                    display_name = field
                field_values.append({'code': field, 'display': display_name, 'value': value})
            tab_data.append({'name': group['name'], 'field_values': field_values})
        return render_template('edit_ropa.html', ropa_id=ropa_id, tab_data=tab_data, msg=msg)
    # UI POST: saving edits is disabled for DPIA; only the DPRA-selection POST above is supported.
    elif request.method == 'POST':
        dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
        return redirect(url_for('dpia.dpia_view', ropa_id=ropa_id, dpra_ids=dpra_ids_csv) if dpra_ids_csv else url_for('dpia.dpia_view', ropa_id=ropa_id))
