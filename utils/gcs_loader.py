import os
import io
import pandas as pd
import logging
import time
from typing import Dict, List, Optional, Tuple
from utils.config import VertexAIConfig
from google.cloud import storage
from utils.config import GCSConfig

logger = logging.getLogger(__name__)

# Prompt-building configuration lives in utils.prompt_building; re-export here for backward compatibility.
from utils.prompt_building import MAPPING_RULES, LLM_COLUMNS, QUESTIONS, _link_matches_ropa, _normalize_simple_id

DPRA_CACHE = None
ROPA_CACHE = None
LIA_CACHE = None
DELCON_CACHE = None
DPIA_CACHE = None

# Caches for the loaded dataframes to avoid repeated GCS reads. 
# These are populated at module import and can be refreshed by calling load_files() again.
if not GCSConfig.is_enabled():
    raise ValueError("GCS_BUCKET_NAME must be configured. Set the GCS_BUCKET_NAME environment variable.")
gcs_bucket=GCSConfig.get_bucket_name()
dpra_blob=GCSConfig.get_dpra_blob() # dpra_blo, ropa_blob, lia_blob, delcon_blob, dpia_blob
ropa_blob=GCSConfig.get_ropa_blob()
lia_blob=GCSConfig.get_lia_blob()
delcon_blob=GCSConfig.get_delcon_blob()
dpia_blob=GCSConfig.get_dpia_blob()


def get_linked_dpra_options(ropa_id: str, dpra_df: Optional[pd.DataFrame]) -> Tuple[List[Dict[str, str]], int, Optional[str]]:
    """Return DPRA checkbox options linked to a RoPA ID.

    Returns: (options, linked_total_count, error_message)

    options is a list of dicts like: {"id": "123", "title": "Some title"}
    """
    if dpra_df is None or dpra_df.empty:
        return [], 0, "DPRA data is currently unavailable."

    link_col = next(
        (
            col
            for col in [
                "dpra.RoPA_ID",
                "dpra.ROPA_ID",
                "dpra.Connected RoPA entries",
                "dpra.connected ropa id",
            ]
            if col in dpra_df.columns
        ),
        None,
    )
    if link_col is None:
        return [], 0, "DPRA linkage column not found."

    id_col = next((col for col in ["dpra.ID", "dpra.Id", "dpra.id"] if col in dpra_df.columns), None)
    if id_col is None:
        linked_total_count = int(dpra_df[link_col].map(lambda value: _link_matches_ropa(value, _normalize_simple_id(ropa_id))).sum())
        return [], linked_total_count, "DPRA ID column not found."

    ropa_id_normalized = _normalize_simple_id(ropa_id)
    linked_df = dpra_df[dpra_df[link_col].map(lambda value: _link_matches_ropa(value, ropa_id_normalized))]
    linked_total_count = len(linked_df)
    if linked_df.empty:
        return [], 0, None

    title_col = "dpra.Title" if "dpra.Title" in linked_df.columns else None
    options: List[Dict[str, str]] = []
    seen: set[str] = set()
    for _, row in linked_df.iterrows():
        raw_id = row.get(id_col, "")
        if pd.isna(raw_id):
            continue
        dpra_id = _normalize_simple_id(raw_id)
        if not dpra_id or dpra_id in seen:
            continue

        title = ""
        if title_col is not None:
            raw_title = row.get(title_col, "")
            if pd.notna(raw_title):
                title = str(raw_title).strip()
                if title.lower() == "nan":
                    title = ""

        options.append({"id": dpra_id, "title": title})
        seen.add(dpra_id)

    def _sort_key(option: Dict[str, str]):
        text = option.get("id", "")
        return (0, int(text)) if text.isdigit() else (1, text)

    options.sort(key=_sort_key)
    return options, linked_total_count, None


def save_df_to_gcs(df: pd.DataFrame, bucket_name: str, blob_name: str) -> None:
    """Save a DataFrame as an Excel file to Google Cloud Storage."""
    if os.environ.get("ENABLE_GCS_WRITE", "1") != "1":
        logger.info("GCS write disabled (set ENABLE_GCS_WRITE=1 to enable). Skipping upload.")
        return
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False)
    buffer.seek(0)
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    blob.upload_from_file(
        buffer,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

def _load_excel_from_gcs():
    """Load Excel file from Google Cloud Storage"""
    try:            
        credentials_path = VertexAIConfig.get_credentials_path()

        if credentials_path:
            # Local with credentials file
            if os.path.exists(credentials_path):
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path
            else:
                # In containerized/GCP runtimes, credentials files are often not baked into the image.
                # Prefer falling back to Application Default Credentials (ADC) instead of failing hard.
                logger.warning(
                    "Configured credentials file not found: %s. Falling back to Application Default Credentials.",
                    credentials_path,
                )
                if 'GOOGLE_APPLICATION_CREDENTIALS' in os.environ:
                    del os.environ['GOOGLE_APPLICATION_CREDENTIALS']
        else:
            # Using Application Default Credentials (GCP)
            if 'GOOGLE_APPLICATION_CREDENTIALS' in os.environ:
                del os.environ['GOOGLE_APPLICATION_CREDENTIALS']
            logger.info("Using Application Default Credentials")

        max_attempts = 3
        base_delay_seconds = 0.5

        for attempt in range(1, max_attempts + 1):
            try:
                client = storage.Client()
                bucket = client.bucket(gcs_bucket)
                dpra_blob_obj = bucket.blob(dpra_blob) # dpra_blo, ropa_blob, lia_blob, delcon_blob, dpia_blob
                ropa_blob_obj = bucket.blob(ropa_blob)
                lia_blob_obj = bucket.blob(lia_blob)
                delcon_blob_obj = bucket.blob(delcon_blob)
                dpia_blob_obj = bucket.blob(dpia_blob)

                dpra_content = dpra_blob_obj.download_as_bytes()
                ropa_content = ropa_blob_obj.download_as_bytes()
                lia_content = lia_blob_obj.download_as_bytes()
                delcon_content = delcon_blob_obj.download_as_bytes()
                dpia_content = dpia_blob_obj.download_as_bytes()
                logger.info("Successfully downloaded files from bucket.")
                return dpra_content, ropa_content, lia_content, delcon_content, dpia_content
            except Exception as auth_or_download_error:
                error_text = str(auth_or_download_error)
                is_transient_jwt_error = (
                    "invalid_grant" in error_text.lower()
                    and "invalid jwt signature" in error_text.lower()
                )
                if not is_transient_jwt_error or attempt == max_attempts:
                    raise

                delay_seconds = base_delay_seconds * attempt
                logger.warning(
                    "Transient GCP auth error on attempt %s/%s: %s. Retrying in %.1fs...",
                    attempt,
                    max_attempts,
                    auth_or_download_error,
                    delay_seconds,
                )
                time.sleep(delay_seconds)
           
    except Exception as e:
        raise Exception(f"Failed to download file from GCS: {str(e)}")


def load_files():
    """Load Excel files from GCS, preprocess them, and store in module-level caches."""
    try:        
        logger.info("Loading RoPA files to dataframes")
        dpra_content, ropa_content, lia_content, delcon_content, dpia_content = _load_excel_from_gcs()
        dpra_object = io.BytesIO(dpra_content)
        ropa_object = io.BytesIO(ropa_content)
        lia_object = io.BytesIO(lia_content)
        delcon_object = io.BytesIO(delcon_content)
        dpia_object = io.BytesIO(dpia_content)
        
        dpra_df = pd.read_excel(
            dpra_object,
            sheet_name="Sheet1",
            header=0
        )
        dpra_df.columns = [f"dpra.{col}" if not str(col).startswith('dpra.') else col for col in dpra_df.columns]
        dpra_object.seek(0)

        ropa_df = pd.read_excel(
            ropa_object,
            sheet_name="query (9)",
            header=0
        )
        ropa_df.columns = [f"ropa.{col}" if not str(col).startswith('ropa.') else col for col in ropa_df.columns]
        ropa_object.seek(0)

        lia_df = pd.read_excel(
            lia_object,
            sheet_name="Legitimate Interest Assessment",
            header=0
        )
        lia_df.columns = [f"lia.{col}" if not str(col).startswith('lia.') else col for col in lia_df.columns]
        lia_object.seek(0)

        delcon_df = pd.read_excel(
            delcon_object,
            sheet_name="query (10)",
            header=0
        )
        delcon_df.columns = [f"delcon.{col}" if not str(col).startswith('delcon.') else col for col in delcon_df.columns]
        delcon_object.seek(0)

        dpia_df = pd.read_excel(
            dpia_object,
            sheet_name="Sheet1",
            header=0
        )
        dpia_object.seek(0)
        logger.info(f"Loaded all the RoPA files: {len(dpra_df)}, {len(ropa_df)}, {len(lia_df)}, {len(delcon_df)}, {len(dpia_df)} rows successfully.")
           
        global DPRA_CACHE, ROPA_CACHE, LIA_CACHE, DELCON_CACHE, DPIA_CACHE
        DPRA_CACHE = dpra_df
        ROPA_CACHE = ropa_df
        LIA_CACHE = lia_df
        DELCON_CACHE = delcon_df
        DPIA_CACHE = dpia_df
        return dpra_df, ropa_df, lia_df, delcon_df, dpia_df
           
    except Exception as e:
        logger.error(f"Failed to load register files: {str(e)}")
        raise
# Load caches at module import
try:
    load_files()
except Exception as e:
    logger.error(f"Failed to initialize caches: {e}")
