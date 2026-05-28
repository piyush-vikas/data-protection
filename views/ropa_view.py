from flask import Blueprint, render_template, request
import logging
import utils.gcs_loader as excel_loader
from flask import redirect, url_for


bp_ropa = Blueprint('ropa', __name__)

@bp_ropa.route('/ropa/<ropa_id>', methods=['GET', 'POST'])
def ropa_view(ropa_id):
	"""Render and optionally update the RoPA record for the given RoPA ID."""
	if request.method == 'POST':
		# Saving/editing is disabled; redirect back to the GET view preserving query params.
		dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
		return redirect(url_for('ropa.ropa_view', ropa_id=ropa_id, dpra_ids=dpra_ids_csv) if dpra_ids_csv else url_for('ropa.ropa_view', ropa_id=ropa_id))

	ropa_df = excel_loader.ROPA_CACHE
	dpra_df = excel_loader.DPRA_CACHE
	# Convert ropa_id to int for filtering
	try:
		logging.info(f"The Creation started for RoPA ID : {ropa_id}")
		ropa_id_cast = int(ropa_id)
		filtered_df = ropa_df[ropa_df['ropa.ID'] == ropa_id_cast]
	except ValueError:
		filtered_df = ropa_df[ropa_df['ropa.ID'].astype(str).str.contains(str(ropa_id), case=False, na=False)]
	record = filtered_df.iloc[0] if not filtered_df.empty else None

	linked_dpra_ids = []
	if dpra_df is not None and not dpra_df.empty:
		link_col = next(
			(col for col in [
				'dpra.RoPA_ID',
				'dpra.ROPA_ID',
				'dpra.Connected RoPA entries',
				'dpra.connected ropa id',
			] if col in dpra_df.columns),
			None,
		)
		id_col = 'dpra.ID' if 'dpra.ID' in dpra_df.columns else None
		if link_col and id_col:
			linked_rows = dpra_df[dpra_df[link_col].map(lambda value: excel_loader._link_matches_ropa(value, str(ropa_id)))]
			linked_dpra_ids = sorted({excel_loader._normalize_simple_id(value) for value in linked_rows[id_col].dropna().tolist() if excel_loader._normalize_simple_id(value)})

	# If dpra_ids were selected on the homepage, only show/use those from this point onwards.
	selected_dpra_ids_csv = (request.args.get('dpra_ids') or '').strip()
	if selected_dpra_ids_csv:
		selected_set = {excel_loader._normalize_simple_id(item) for item in selected_dpra_ids_csv.split(',') if excel_loader._normalize_simple_id(item)}
		linked_dpra_ids = [dpra_id for dpra_id in linked_dpra_ids if dpra_id in selected_set]

	# Group columns for tabs (4 sub-tabs, using prefixed names)
	tab_groups = [
		{
			'name': 'General & Processing',
			'fields': ['ropa.ID', 'ropa.1.1 Processing Activity Name', 'ropa.1.2 Description of Personal Data Processing', 'ropa.1.3 Valid from', 'ropa.1.4 Is active?', 'ropa.2.1 Purpose of Personal Data Processing', 'ropa.2.2 Categories of Personal Data Processing Activities', 'ropa.2.2.1 Other Categories of Personal Data Processing Activities', 'ropa.2.3 Categories of Data Subjects', 'ropa.2.3.1 Other Categories of Data Subjects', 'ropa.Categories of Personal Data']
		},
		{
			'name': 'Data & Recipients',
			'fields': ['ropa.4.1 Categories of Internal Recipients', 'ropa.4.1.1 Other Categories of Internal Recipients', 'ropa.4.2 Categories of External Recipients', 'ropa.4.2.1 Other Categories of External Recipients', 'ropa.4.3 Provider DBG (Data Processor)', 'ropa.4.4 Provider Non-DBG (Data Processor)', 'ropa.4.4.1 Other Provider non-DBG', 'ropa.4.5 User DBG (Data Controller)', 'ropa.4.6 User Non-DBG (Data Controller)', 'ropa.4.6.1 Other User non-DBG', 'ropa.4.7 Data Processing Agreement Reference', 'ropa.4.8 Joint Controllership Scenario', 'ropa.4.10 Involved DBG Offices and Branches']
		},
		{
			'name': 'Security, Risk & Legal',
			'fields': ['ropa.5.1 Corporate Information Security Policy', 'ropa.5.2 Corporate TOM Documentation', 'ropa.5.3 Other Documents', 'ropa.5.4 Further Measures', 'ropa.5.4.1 Pseudonymity', 'ropa.5.4.2 Encryption', 'ropa.5.4.3 Confidentiality', 'ropa.5.4.4 Integrity', 'ropa.5.4.5 Availability', 'ropa.5.4.6 Resilience', 'ropa.5.4.7 Business Continuity', 'ropa.5.5 Other measures', 'ropa.6.1 Risk Trigger', 'ropa.6.2 Data Protection Risk Assessment', 'ropa.6.3 Data Protection Impact Assessment (DPIA)', 'ropa.7.1 Data Source', 'ropa.7.1.1 Other Data Source', 'ropa.7.2 Legal Basis for Personal Data Processing', 'ropa.7.2.1 Other Legal Basis for Personal Data Processing', 'ropa.7.2.2 Legitimate Interest Assessment', 'ropa.7.3 Information of the Data Subject', 'ropa.7.3.1 Description of Information', 'ropa.8.2 Last review date', 'ropa.8.3. Next Review Due', 'ropa.Involved Applications', 'ropa.8.5 Cloud Service', 'ropa.8.6 Outsourcing: Contract ID', 'ropa.8.7 MCP ID', 'ropa.8.8 GRC Reference', 'ropa.8.9 References', 'ropa.8.10 Comments', 'ropa.Created']
		},
		{
			'name': 'Personal Data Classes',
			'fields': ['ropa.3.1 Categories of Personal Data', 'ropa.3.1.1 Categories of personal data (protective class 1)', 'ropa.3.1.2 Categories of personal data (protective class 2)', 'ropa.3.1.3 Categories of personal data (protective class 3)']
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
	return render_template('edit_ropa.html', ropa_id=ropa_id, tab_data=tab_data, msg=msg, linked_dpra_ids=linked_dpra_ids)
