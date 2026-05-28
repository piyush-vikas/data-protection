"""
Production deployment:
Run with Gunicorn using:
    gunicorn app:app
You can specify workers and bind address, e.g.:
    gunicorn -w 4 -b 0.0.0.0:8000 app:app
"""

import warnings
import logging
from datetime import datetime
warnings.filterwarnings("ignore", category=FutureWarning)
from flask import Flask, render_template, request, jsonify


from views.dpia_view import bp_dpia
from views.ropa_view import bp_ropa
from views.dpra_view import bp_dpra
from views.lia_view import bp_lia
import utils.gcs_loader as excel_loader

app = Flask(__name__)

# Note: a server cannot forcibly clear an existing browser cache, but it can instruct
# the browser not to cache responses. This helps ensure UI changes reflect immediately.
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0


@app.after_request
def _disable_browser_cache(response):
    """Set response headers to disable browser caching."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

app.register_blueprint(bp_dpia)
app.register_blueprint(bp_ropa)
app.register_blueprint(bp_dpra)
app.register_blueprint(bp_lia)


logging.basicConfig(
    level=logging.INFO,  # or logging.DEBUG for more details
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

# Configure DSPy to use the Daisy LLM endpoint ONCE at startup.
# All section modules share this global DSPy LM via dspy.settings.
try:
    from utils.dspy_config import configure_dspy
    _dspy_lm = configure_dspy()
    logging.info("DSPy configured: model=%s", _dspy_lm.model)
except Exception as _dspy_err:
    logging.error("DSPy configuration failed — pipeline calls will error: %s", _dspy_err)

try:
    if excel_loader.ROPA_CACHE is None or excel_loader.DPRA_CACHE is None:
        excel_loader.load_files()
except Exception as e:
    logging.error(f"Failed to load files during app initialization: {e}")
    logging.warning("App will start with empty caches. Files can be loaded later.")

# Home page for RoPA ID input
@app.route('/', methods=['GET', 'POST'])
def home():
    """Render the homepage and drive the RoPA→DPRA selection flow."""
    error_message = None
    submitted_ropa_id = ""

    # Multi-step homepage:
    # - Step 1: enter RoPA ID
    # - Step 2: select linked DPRA(s) and continue to DPIA
    step = request.form.get('step', '').strip() if request.method == 'POST' else ''

    if request.method == 'POST' and step == 'select_dpra':
        submitted_ropa_id = request.form.get('ropa_id', '').strip()
        selected_ids = [item.strip() for item in request.form.getlist('selected_dpra_ids') if item and item.strip()]
        if not submitted_ropa_id:
            error_message = "Please enter a RoPA ID."
        elif not selected_ids:
            options, linked_total_count, dpra_error = excel_loader.get_linked_dpra_options(submitted_ropa_id, excel_loader.DPRA_CACHE)
            error_message = dpra_error or "Please select at least one DPRA to continue."
            return render_template(
                'home.html',
                error_message=error_message,
                ropa_id=submitted_ropa_id,
                mode='select_dpra',
                dpra_options=options,
                dpra_linked_total_count=linked_total_count,
            )
        else:
            dpra_ids_csv = ",".join(selected_ids)
            return render_template('redirect.html', ropa_id=submitted_ropa_id, dpra_ids=dpra_ids_csv, target='dpia')

    if request.method == 'POST':
        submitted_ropa_id = request.form.get('ropa_id', '').strip()
        if not submitted_ropa_id:
            error_message = "Please enter a RoPA ID."
        elif excel_loader.ROPA_CACHE is None or excel_loader.ROPA_CACHE.empty or 'ropa.ID' not in excel_loader.ROPA_CACHE.columns:
            error_message = "RoPA data is currently unavailable. Please try again later."
        else:
            ropa_ids = excel_loader.ROPA_CACHE['ropa.ID'].astype(str).str.strip()
            if submitted_ropa_id in set(ropa_ids):
                options, linked_total_count, dpra_error = excel_loader.get_linked_dpra_options(submitted_ropa_id, excel_loader.DPRA_CACHE)
                return render_template(
                    'home.html',
                    error_message=dpra_error,
                    ropa_id=submitted_ropa_id,
                    mode='select_dpra',
                    dpra_options=options,
                    dpra_linked_total_count=linked_total_count,
                )
            error_message = "RoPA ID not found. Please enter the correct RoPA ID."

    return render_template('home.html', error_message=error_message, ropa_id=submitted_ropa_id)



@app.route('/health', methods=['POST'])
def health_check():
    """Return a lightweight JSON health response and a dummy DPIA payload."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({
            "status": "error",
            "message": "A valid JSON payload is required for the health check."
        }), 400

    section_key = excel_loader.LLM_COLUMNS[0] if excel_loader.LLM_COLUMNS else "2.1.1"
    dpia_payload = {
        section_key: {
            "value": f"Dummy data generated for {section_key}",
            "status": "healthy"
        }
    }

    return jsonify({
        "status": "healthy",
        "generatedAt": datetime.utcnow().isoformat() + "Z",
        "dpia": {
            "2.1.1": "2.1.1",
            "2.1.2": "2.1.2",
            "2.1.3": "2.1.3",
            "2.2.1": "2.2.1",
            "2.2.2": "2.2.2",
            "2.2.3": "2.2.3",
            "3.1.1": "3.1.1",
            "3.1.2": "3.1.2",
            "3.1.3": "3.1.3",
            "3.1.4": "3.1.4",
            "3.1.5": "3.1.5",
            "3.2.1": "3.2.1",
            "3.2.2": "3.2.2",
            "3.2.3": "3.2.3",
            "3.2.4": "3.2.4",
            "3.2.5": "3.2.5",
            "3.2.6": "3.2.6",
            "3.2.7": "3.2.7",
            "3.3.1": "3.3.1",
            "3.3.2": "3.3.2",
            "3.3.3": "3.3.3",
            "3.3.4": "3.3.4",
            "3.3.5": "3.3.5"
        }
    })


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)