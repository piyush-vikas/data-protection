import logging
from flask import Blueprint, render_template, request
import utils.gcs_loader as excel_loader
from flask import redirect, url_for

bp_dpra = Blueprint('dpra', __name__)

logging.basicConfig(level=logging.INFO)

@bp_dpra.route('/dpra/<ropa_id>', methods=['GET', 'POST'])
def dpra_view(ropa_id):
	"""Render and optionally update DPRA records linked to a RoPA ID."""
	if request.method == 'POST':
		# Saving/editing is disabled; redirect back to the GET view preserving query params.
		dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
		dpra_id = (request.args.get('dpra_id') or request.form.get('selected_dpra_id') or '').strip()
		return redirect(url_for('dpra.dpra_view', ropa_id=ropa_id, dpra_id=dpra_id, dpra_ids=dpra_ids_csv) if (dpra_id or dpra_ids_csv) else url_for('dpra.dpra_view', ropa_id=ropa_id))

	dpra_df = excel_loader.DPRA_CACHE

	if dpra_df is None or dpra_df.empty:
		return render_template('edit_ropa.html', ropa_id=ropa_id, tab_data=[], msg='DPRA data is currently unavailable.', dpra_tab_ids=[], selected_dpra_id='')

	link_col = next(
		(col for col in [
			"dpra.RoPA_ID",
			"dpra.ROPA_ID",
			"dpra.Connected RoPA entries",
			"dpra.connected ropa id",
		] if col in dpra_df.columns),
		None,
	)
	if link_col is None:
		return render_template('edit_ropa.html', ropa_id=ropa_id, tab_data=[], msg='DPRA linkage column not found.', dpra_tab_ids=[], selected_dpra_id='')

	ropa_id_normalized = excel_loader._normalize_simple_id(ropa_id)
	linked_df = dpra_df[dpra_df[link_col].map(lambda value: excel_loader._link_matches_ropa(value, ropa_id_normalized))]

	# If the user has selected specific DPRA IDs on the homepage, filter the DPRA tab to only those.
	selected_dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
	selected_dpra_ids = [item.strip() for item in selected_dpra_ids_csv.split(',') if item.strip()] if selected_dpra_ids_csv else []
	filtered_df = linked_df
	id_col = "dpra.ID" if "dpra.ID" in dpra_df.columns else None
	if selected_dpra_ids and id_col and not linked_df.empty:
		selected_set = {excel_loader._normalize_simple_id(item) for item in selected_dpra_ids}
		filtered_df = linked_df[linked_df[id_col].astype(str).map(excel_loader._normalize_simple_id).isin(selected_set)]

	linked_total_count = len(filtered_df)

	# Use the filtered_df for tabs and editing.
	id_col = "dpra.ID" if "dpra.ID" in dpra_df.columns else None
	dpra_tab_ids = []
	if id_col and not filtered_df.empty:
		seen = set()
		for value in filtered_df[id_col].dropna().tolist():
			text = excel_loader._normalize_simple_id(value)
			if text and text not in seen:
				seen.add(text)
				dpra_tab_ids.append(text)

	selected_dpra_id = (request.args.get('dpra_id') or request.form.get('selected_dpra_id') or '').strip()
	if not selected_dpra_id and dpra_tab_ids:
		selected_dpra_id = dpra_tab_ids[0]

	selected_df = filtered_df
	if id_col and selected_dpra_id:
		selected_df = filtered_df[filtered_df[id_col].astype(str).map(excel_loader._normalize_simple_id) == excel_loader._normalize_simple_id(selected_dpra_id)]
		if selected_df.empty:
			selected_df = filtered_df
			selected_dpra_id = dpra_tab_ids[0] if dpra_tab_ids else ''

	record = selected_df.iloc[0] if not selected_df.empty else None

	tab_groups = [
		{
			'name': 'General',
			'fields': ['dpra.ID', 'dpra.Status', 'dpra.Title', 'dpra.1.5', 'dpra.1.4', 'dpra.ROPA_ID', 'dpra.1.5.1', 'dpra.1.6', 'dpra.1.7', 'dpra.1.8', 'dpra.1.9', 'dpra.1.10', 'dpra.1.11', 'dpra.1.12', 'dpra.1.13', 'dpra.1.14', 'dpra.1.15', 'dpra.1.16', 'dpra.1.17', 'dpra.1.18', 'dpra.Data Categories']
		},
		{
			'name': 'Assessment',
			'fields': ['dpra.External Suppliers', 'dpra.Assessment', 'dpra.DPO Comments', 'dpra.Result', 'dpra.1.5.2', 'dpra.4.10', 'dpra.4.11']
		},
		{
			'name': 'Sections 2',
			'fields': ['dpra.2.1', 'dpra.2.2', 'dpra.2.3', 'dpra.2.5', 'dpra.2.6', 'dpra.2.7', 'dpra.2.8', 'dpra.2.9', 'dpra.2.10']
		},
		{
			'name': 'Sections 3',
			'fields': ['dpra.3.1', 'dpra.3.2', 'dpra.3.3', 'dpra.3.4', 'dpra.3.5', 'dpra.3.6', 'dpra.3.7', 'dpra.3.8', 'dpra.3.9', 'dpra.3.10']
		},
		{
			'name': 'Sections 4',
			'fields': ['dpra.4.1', 'dpra.4.2', 'dpra.4.3', 'dpra.4.4', 'dpra.4.5', 'dpra.4.6', 'dpra.4.7', 'dpra.4.8', 'dpra.4.9', 'dpra.4.12', 'dpra.4.13']
		}
	]

	msg = ''

	tab_data = []
	for group in tab_groups:
		fields = [f for f in group['fields'] if record is not None and f in record]
		field_values = [
			{'code': field, 'display': field, 'value': record[field] if field in record else ''}
			for field in fields
		]
		if fields:
			tab_data.append({'name': group['name'], 'field_values': field_values})
	return render_template(
		'edit_ropa.html',
		ropa_id=ropa_id,
		tab_data=tab_data,
		msg=msg,
		dpra_tab_ids=dpra_tab_ids,
		selected_dpra_id=selected_dpra_id,
		dpra_linked_total_count=linked_total_count,
	)
