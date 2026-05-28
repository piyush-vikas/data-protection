"""
Shared DSPy configuration.

Call configure_dspy() ONCE at application startup (e.g. in app.py, before
the first request is served). After that, all section modules will
automatically use the configured LM via dspy.settings.

Auth note:
    Daisy uses the Azure-style "api-key" request header, so we use the
    azure/ LiteLLM prefix which sends "api-key: ..." instead of "Authorization: Bearer ...".

Search grounding conflict:
    Daisy's Gemini activates Search grounding autonomously for some prompts.
    Gemini rejects `response_format` (controlled generation) when a Search tool is active:
      "Unable to submit request because controlled generation is not supported with Search tool."
    Fix: strip `response_format` from every LM call at the forward() level.
    The JSON schema is still injected into the prompt body by DSPy's JSONAdapter, so
    the model still outputs valid JSON — we just remove the API-level enforcement that
    conflicts with Search.
"""

from __future__ import annotations

import logging

import dspy
import litellm

from utils.config import DaisyConfig

logger = logging.getLogger(__name__)


def configure_dspy() -> dspy.LM:
    """
    Wire DSPy to the Daisy endpoint using settings from DaisyConfig.
    Returns the configured LM instance (with Search-grounding patch applied).

    Example (app.py):
        from utils.dspy_config import configure_dspy
        configure_dspy()          # call once at startup
    """
    # Daisy uses an internal certificate — disable SSL verification to match
    # the behaviour of DaisyAIManager (which uses requests.post(..., verify=False)).
    litellm.ssl_verify = False  # Daisy has an internal certificate

    full_url: str = DaisyConfig.get_api_url()
    model_name: str = DaisyConfig.get_model_name()

    # Extract base host: "https://host" from "https://host/openai/deployments/model/chat/completions"
    # azure/ prefix → LiteLLM appends /openai/deployments/{model}/chat/completions automatically.
    if "/openai/deployments/" in full_url:
        api_base = full_url.split("/openai/deployments/")[0]
    else:
        api_base = full_url.removesuffix("/chat/completions")

    thinking_budget: int = DaisyConfig.get_thinking_budget()

    lm = dspy.LM(
        f"azure/{model_name}",   # azure/ → LiteLLM sends "api-key" header
        api_base=api_base,
        api_key=DaisyConfig.get_api_key(),
        temperature=DaisyConfig.get_temperature(),
        max_tokens=DaisyConfig.get_max_output_tokens(),
        top_p=DaisyConfig.get_top_p(),
        cache=False,  # disable DSPy caching to ensure fresh calls to LM (Daisy handles its own caching)
        extra_body={"custom_fields": {"configuration": {"thinking": {"include_thoughts": False, "thinking_budget": thinking_budget}}}},
    )

    # ── Search-grounding patch ────────────────────────────────────────────────
    # tools=[] blocks Gemini's server-side Search grounding, which conflicts
    # with response_format (controlled generation) and causes HTTP 400.
    _orig_forward = lm.forward

    def _forward_no_search(prompt=None, messages=None, **kwargs):
        kwargs["tools"] = []
        return _orig_forward(prompt=prompt, messages=messages, **kwargs)

    lm.forward = _forward_no_search
    # ─────────────────────────────────────────────────────────────────────────

    dspy.configure(lm=lm)
    return lm
