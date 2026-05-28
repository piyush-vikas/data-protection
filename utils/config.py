import os
import logging
from typing import Optional

from dotenv import load_dotenv

# Single source of truth for environment loading.
# All other modules should import config values from this file rather than calling load_dotenv themselves.
_DOTENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
load_dotenv(dotenv_path=_DOTENV_PATH)

# Optional: set PRINT_CONFIG_ON_STARTUP=1 in .env to verify env loading.
# Avoid printing secrets (API keys, tokens).
if os.environ.get("PRINT_CONFIG_ON_STARTUP", "0") == "1":
    print(f"[config] loaded dotenv from: {_DOTENV_PATH}")
    print(f"[config] GCS_BUCKET_NAME={os.environ.get('GCS_BUCKET_NAME')}")
    print(f"[config] DAISY_MODEL_NAME={os.environ.get('DAISY_MODEL_NAME')}")
    print(f"[config] HTTP_PROXY={os.environ.get('HTTP_PROXY')}")
    print(f"[config] HTTPS_PROXY={os.environ.get('HTTPS_PROXY')}")


logger = logging.getLogger(__name__)


class GCSConfig:
    """Configuration for Google Cloud Storage"""
    _cache = {}
   
    @classmethod
    def get_bucket_name(cls) -> Optional[str]:
        """Return the configured GCS bucket name (or a default)."""
        if 'bucket_name' not in cls._cache:
            cls._cache['bucket_name'] = os.environ.get('GCS_BUCKET_NAME', 'dataprotection-ropa-files')
        return cls._cache['bucket_name']
   
    @classmethod
    def get_dpra_blob(cls) -> str:
        """Return the configured DPRA Excel blob name."""
        if 'dpra_blob_name' not in cls._cache:
            cls._cache['dpra_blob_name'] = os.environ.get('GCS_DPRA_BLOB_NAME', 'DPRA_normalized.xlsx')
        return cls._cache['dpra_blob_name']
    
    @classmethod
    def get_lia_blob(cls) -> str:
        """Return the configured LIA Excel blob name."""
        if 'lia_blob_name' not in cls._cache:
            cls._cache['lia_blob_name'] = os.environ.get('GCS_LIA_BLOB_NAME', 'Legitimate_Interest_Assessment.xlsx')
        return cls._cache['lia_blob_name']
    
    @classmethod
    def get_ropa_blob(cls) -> str:
        """Return the configured RoPA Excel blob name."""
        if 'ropa_blob_name' not in cls._cache:
            cls._cache['ropa_blob_name'] = os.environ.get('GCS_ROPA_BLOB_NAME', 'RoPA.xlsx')
        return cls._cache['ropa_blob_name']
    
    @classmethod
    def get_delcon_blob(cls) -> str:
        """Return the configured deletion/retention Excel blob name."""
        if 'delcon_blob_name' not in cls._cache:
            cls._cache['delcon_blob_name'] = os.environ.get('GCS_DELCON_BLOB_NAME', 'RoPA_DeletionPeriods.xlsx')
        return cls._cache['delcon_blob_name']
    
    @classmethod
    def get_dpia_blob(cls) -> str:
        """Return the configured DPIA Excel blob name."""
        if 'dpia_blob_name' not in cls._cache:
            cls._cache['dpia_blob_name'] = os.environ.get('GCS_DPIA_BLOB_NAME', 'dpia_ai.xlsx')
        return cls._cache['dpia_blob_name']
   
    @classmethod
    def is_enabled(cls) -> bool:
        """Check if Google Cloud Storage is configured"""
        if 'is_enabled' not in cls._cache:
            cls._cache['is_enabled'] = cls.get_bucket_name() is not None
        return cls._cache['is_enabled']

class VertexAIConfig:
    """Configuration for Google Cloud Vertex AI"""
    _cache = {}
   
    @classmethod
    def get_credentials_path(cls, base_dir: str = None) -> Optional[str]:
        """Return the service-account JSON path under `credentials/` (or None for ADC)."""
        if base_dir is None:
            # Set base_dir to workspace root where credentials folder is located
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        cache_key = f'credentials_path_{base_dir}'
        if cache_key not in cls._cache:
            # IMPORTANT:
            # - In Cloud Run (and other GCP runtimes) prefer Application Default Credentials (ADC)
            #   via the attached service account.
            # - Only use a local JSON file when explicitly configured.
            credentials_file = os.environ.get("VERTEX_AI_CREDENTIALS_FILE", "")
            if not credentials_file:
                logger.info("No VERTEX_AI_CREDENTIALS_FILE specified, will use Application Default Credentials")
                cls._cache[cache_key] = None
            else:
                credentials_dir = os.path.join(base_dir, "credentials")
                credentials_path = os.path.join(credentials_dir, credentials_file)
                logger.info(f"Using credentials file: {credentials_path}")
                cls._cache[cache_key] = credentials_path
        return cls._cache[cache_key]


class DaisyConfig:
    """Configuration for Daisy (Dial/OpenAI-compatible) model invocation."""

    _cache = {}

    @classmethod
    def get_api_url(cls) -> str:
        """Return the Daisy chat-completions endpoint URL."""
        if 'api_url' not in cls._cache:
            cls._cache['api_url'] = os.environ.get(
                "DAISY_API_URL",
                "https://daisy-api.crplinux.dev.gcp.dbgcloud.io/openai/deployments/gemini-2.5-flash/chat/completions",
            )
        return cls._cache['api_url']

    @classmethod
    def get_api_key(cls) -> str:
        """Return the Daisy API key (empty string if not set)."""
        if 'api_key' not in cls._cache:
            cls._cache['api_key'] = os.environ.get("DAISY_API_KEY", "for-development-only-cd75e26b-7018-4c65-8c12")
        return cls._cache['api_key']

    @classmethod
    def get_model_name(cls) -> str:
        """Return the Daisy model deployment name."""
        if 'model_name' not in cls._cache:
            cls._cache['model_name'] = os.environ.get("DAISY_MODEL_NAME", "gemini-2.5-flash")
        return cls._cache['model_name']

    @classmethod
    def get_temperature(cls) -> float:
        """Return the sampling temperature."""
        if 'temperature' not in cls._cache:
            cls._cache['temperature'] = float(os.environ.get('TEMPERATURE', '0.5'))
        return cls._cache['temperature']

    @classmethod
    def get_top_p(cls) -> float:
        """Return the nucleus sampling parameter (top_p)."""
        if 'top_p' not in cls._cache:
            cls._cache['top_p'] = float(os.environ.get('TOP_P', '0.1'))
        return cls._cache['top_p']

    @classmethod
    def get_max_output_tokens(cls) -> int:
        """Return the maximum output token count for Daisy responses."""
        if 'max_output_tokens' not in cls._cache:
            cls._cache['max_output_tokens'] = int(os.environ.get('MAX_OUTPUT_TOKENS', '25000'))
        return cls._cache['max_output_tokens']

    @classmethod
    def get_thinking_budget(cls) -> int:
        """Return the (Gemini) thinking budget value."""
        if 'thinking_budget' not in cls._cache:
            cls._cache['thinking_budget'] = int(os.environ.get("AI_THINKING_BUDGET", "0"))
        return cls._cache['thinking_budget']


class AppConfig:
    """General app-level configuration loaded from environment (.env)."""

    _cache = {}

    @classmethod
    def get_project_id(cls) -> Optional[str]:
        """Return the Google Cloud project ID."""
        if 'proj_id' not in cls._cache:
            cls._cache['proj_id'] = os.environ.get('PROJ_ID', 'dbg-grcit-dev-e1')
        return cls._cache['proj_id']

    @classmethod
    def get_project_location(cls) -> Optional[str]:
        """Return the Google Cloud region/location."""
        if 'proj_location' not in cls._cache:
            cls._cache['proj_location'] = os.environ.get('PROJ_LOCATION', 'europe-west3')
        return cls._cache['proj_location']

    @classmethod
    def get_genai_model(cls) -> Optional[str]:
        """Return the default GenAI model name."""
        if 'genai_model' not in cls._cache:
            cls._cache['genai_model'] = os.environ.get('GENAI_MODEL', 'gemini-2.5-flash')
        return cls._cache['genai_model']

    @classmethod
    def get_http_proxy(cls) -> Optional[str]:
        """Return the HTTP proxy URL (if configured)."""
        if 'http_proxy' not in cls._cache:
            cls._cache['http_proxy'] = os.environ.get('HTTP_PROXY')
        return cls._cache['http_proxy']

    @classmethod
    def get_https_proxy(cls) -> Optional[str]:
        """Return the HTTPS proxy URL (if configured)."""
        if 'https_proxy' not in cls._cache:
            cls._cache['https_proxy'] = os.environ.get('HTTPS_PROXY')
        return cls._cache['https_proxy']
