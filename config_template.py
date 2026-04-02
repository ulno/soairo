# ai-router/config_template.py
#
# Configuration template for SOAIRO — Sovereign AI Router (pronounced "soh-eye-roh").
# Copy this file to ~/.config/ai-router/config.py (the install script will do it for you)
# and edit the values as needed for your environment.
# Runtime sync files (env/status) are written to ~/.local/share/ai-router/.
from pathlib import Path

# --- Server ---
# Port on which the router listens for incoming OpenAI‑compatible requests.
LISTEN_PORT = 8084

# Model name exposed by the router's /v1/models endpoint (and used by Zed integration)
ROUTER_MODEL_NAME = "ai-router-model"

# --- Zed token limits (applied on mode switches) ---
ZED_MAX_TOKENS_ONLINE = 131072
ZED_MAX_OUTPUT_TOKENS_ONLINE = 16384
ZED_MAX_COMPLETION_TOKENS_ONLINE = 32768
ZED_MAX_TOKENS_OFFLINE = 32768
ZED_MAX_OUTPUT_TOKENS_OFFLINE = 8192
ZED_MAX_COMPLETION_TOKENS_OFFLINE = 16384

# --- Remote (self-hosted cluster) ---
REMOTE_URL = "https://your-remote.example.com/v1"
# Example: "gpt-oss-120b"
REMOTE_MODEL = "remote-model"
REMOTE_API_KEY = "REPLACE_WITH_API_KEY"
HEALTH_URL = "https://your-remote.example.com/health"
# Health check timeout (seconds)
HEALTH_CHECK_TIMEOUT = 3.0
# Health check debounce (consecutive checks required to switch modes)
HEALTH_CHECK_DEBOUNCE = 2

# --- Local Llama.cpp Server ---
LOCAL_URL = "http://localhost:8083/v1"
# Example: "Qwen3.5-35B-A3B"
LOCAL_MODEL = "local-model"
LOCAL_API_KEY = "local"
LOCAL_SERVICE = "llama-local.service"

# --- Paths ---
# Model cache override.
# If LMS_CACHE is set, SOAIRO scans ONLY this path.
# If LMS_CACHE is None/undefined, SOAIRO scans the defaults:
# - ~/.cache/lm-studio/models
# - ~/.cache/lm-studio/hub/models
# - ~/.lmstudio/models
# - ~/.lmstudio/hub/models
LMS_CACHE = None
# Optional additional model cache locations to scan (used only when LMS_CACHE is None).
LMS_CACHE_EXTRA = []
# Destination for the flat symlink cache used by the local Llama server.
AI_MODELS = Path(f"{Path.home()}/.local/share/ai-models")
