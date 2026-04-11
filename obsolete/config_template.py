# This file intentionally contains TOML template content in a .py file slot
# so it can be tracked in the current repository layout.
#
# Copy this file to:
#   ~/.config/soairo/config.toml
#
# Then edit it as needed for your setup.

[global]
listen_host = "127.0.0.1"
listen_port = 8084
router_model_name = "ai-router-model"
default_route = "remote"
local_service = "llama-local.service"
health_check_timeout = 3.0

[global.paths]
ai_models = "~/.local/share/ai-models"
# If set, SOAIRO scans ONLY this path for GGUF files.
lms_cache = ""
# Used only when lms_cache is empty.
lms_cache_extra = []

[global.integrations]
update_zed = true
write_env = true
write_status_icon = true
notify = true

[global.zed.online]
max_tokens = 131072
max_output_tokens = 16384
max_completion_tokens = 32768

[global.zed.offline]
max_tokens = 32768
max_output_tokens = 8192
max_completion_tokens = 16384

[[routes]]
name = "local"
kind = "local"
description = "Local llama.cpp route"
tags = ["local"]
model = "Qwen3.5-35B-A3B"
# Either set local_model_file explicitly, or let SOAIRO resolve from ai_models.
local_model_file = ""
local_model_alias = "local"
url = "http://127.0.0.1:8083/v1"
api_key = "local"

[[routes]]
name = "remote"
kind = "remote"
description = "Remote self-hosted route"
tags = ["remote"]
model = "remote-model"
url = "https://your-remote.example.com/v1"
api_key = "env:SOAIRO_REMOTE_API_KEY"
health_url = "https://your-remote.example.com/health"
