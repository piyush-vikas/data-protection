import os
from flask import Blueprint, render_template, request
import utils.gcs_loader as excel_loader
from flask import redirect, url_for

bp_lia = Blueprint('lia', __name__)


@bp_lia.route('/lia/<ropa_id>', methods=['GET', 'POST'])
def lia_view(ropa_id):
	"""Render and optionally update LIA records linked to a RoPA ID."""
	if request.method == 'POST':
		# Saving/editing is disabled; redirect back to the GET view preserving query params.
		dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
		return redirect(url_for('lia.lia_view', ropa_id=ropa_id, dpra_ids=dpra_ids_csv) if dpra_ids_csv else url_for('lia.lia_view', ropa_id=ropa_id))

	lia_df = excel_loader.LIA_CACHE
	try:
		ropa_id_cast = int(ropa_id)
		filtered_df = lia_df[lia_df['lia.Connected RoPA Entries'] == ropa_id_cast]
	except ValueError:
		filtered_df = lia_df[lia_df['lia.Connected RoPA Entries'].astype(str).str.contains(str(ropa_id), case=False, na=False)]
	record = filtered_df.iloc[0] if not filtered_df.empty else None

	tab_groups = [
		{
			'name': 'General & Assessment',
			'fields': ['lia.ID', 'lia.Title', 'lia.Date', 'lia.Connected RoPA Entries', 'lia.Status', 'lia.Part 1: Purpose test', 'lia.Part 2: Necessity test', 'lia.Part 3: Balancing test', 'lia.Reasonable expectations']
		},
		{
			'name': 'Impact & Meta',
			'fields': ['lia.Likely impact', 'lia.Can you offer individuals an opt-out? ', 'lia.Can you rely on legitimate interests for this processing?', 'lia.Do you have any comments to justify your answer?', 'lia.DPO Feedback', 'lia.DPO Comments', 'lia.Assessment']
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

	if os.environ.get('DEBUG_PRINT', '0') == '1':
		first_field = None
		if tab_data and tab_data[0].get('field_values'):
			first_field = tab_data[0]['field_values'][0]
		print(
			"[LIA DEBUG] ropa_id={} tabs={} first_field_type={} first_field={}"
			.format(ropa_id, len(tab_data), type(first_field).__name__, first_field)
		)
	return render_template('edit_ropa.html', ropa_id=ropa_id, tab_data=tab_data, msg=msg)
