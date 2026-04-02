import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "ai-router"
CONFIG_PATH = CONFIG_DIR / "config.py"
LEGACY_CONFIG_PATH = Path.home() / ".local" / "ai-router" / "config.py"
if not CONFIG_PATH.is_file():
    if LEGACY_CONFIG_PATH.is_file():
        sys.stderr.write(
            "Configuration file not found at ~/.config/ai-router/config.py "
            "but legacy config exists at ~/.local/ai-router/config.py. "
            "Please move it to ~/.config/ai-router/config.py.\n"
        )
    else:
        sys.stderr.write(f"Configuration file not found: {CONFIG_PATH}\n")
    sys.exit(1)

spec = importlib.util.spec_from_file_location("ai_router_config", str(CONFIG_PATH))
if spec is None or spec.loader is None:
    sys.stderr.write(f"Failed to load configuration: {CONFIG_PATH}\n")
    sys.exit(1)

config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)

# Export configuration variables
LISTEN_PORT = config.LISTEN_PORT
REMOTE_URL = config.REMOTE_URL
REMOTE_MODEL = config.REMOTE_MODEL
REMOTE_API_KEY = config.REMOTE_API_KEY
HEALTH_URL = config.HEALTH_URL
HEALTH_CHECK_TIMEOUT = getattr(config, "HEALTH_CHECK_TIMEOUT", 3.0)
HEALTH_CHECK_DEBOUNCE = getattr(config, "HEALTH_CHECK_DEBOUNCE", 2)
LOCAL_URL = config.LOCAL_URL
LOCAL_MODEL = config.LOCAL_MODEL
LOCAL_API_KEY = config.LOCAL_API_KEY
LOCAL_SERVICE = config.LOCAL_SERVICE
LMS_CACHE = getattr(config, "LMS_CACHE", None)
LMS_CACHE_EXTRA = getattr(config, "LMS_CACHE_EXTRA", [])
DEFAULT_MODEL_SOURCES = [
    Path.home() / ".cache" / "lm-studio" / "models",
    Path.home() / ".cache" / "lm-studio" / "hub" / "models",
    Path.home() / ".lmstudio" / "models",
    Path.home() / ".lmstudio" / "hub" / "models",
]
AI_MODELS = config.AI_MODELS
ROUTER_MODEL_NAME = getattr(config, "ROUTER_MODEL_NAME", "ai-router-model")

DEFAULT_VERSION = "0.1.4"
VERSION = DEFAULT_VERSION
try:
    version_path = Path(__file__).resolve().parent / "VERSION"
    if version_path.is_file():
        file_version = version_path.read_text(encoding="utf-8").strip()
        if file_version:
            VERSION = file_version
except Exception as e:
    print(f"⚠️ Failed to read VERSION file: {e}")

ROUTER_CONFIG_DIR = Path.home() / ".local" / "share" / "ai-router"
ENV_PATH = ROUTER_CONFIG_DIR / "env.sh"
STATUS_ICON_PATH = ROUTER_CONFIG_DIR / "status_icon"
ZED_SETTINGS_PATH = Path.home() / ".config" / "zed" / "settings.json"

MODE_ONLINE = "online"
MODE_OFFLINE = "offline"

TOKENS_BY_MODE = {
    MODE_ONLINE: getattr(config, "ZED_MAX_TOKENS_ONLINE", 131072),
    MODE_OFFLINE: getattr(config, "ZED_MAX_TOKENS_OFFLINE", 32768),
}

MAX_OUTPUT_TOKENS_BY_MODE = {
    MODE_ONLINE: getattr(config, "ZED_MAX_OUTPUT_TOKENS_ONLINE", 16384),
    MODE_OFFLINE: getattr(config, "ZED_MAX_OUTPUT_TOKENS_OFFLINE", 8192),
}

MAX_COMPLETION_TOKENS_BY_MODE = {
    MODE_ONLINE: getattr(config, "ZED_MAX_COMPLETION_TOKENS_ONLINE", 32768),
    MODE_OFFLINE: getattr(config, "ZED_MAX_COMPLETION_TOKENS_OFFLINE", 16384),
}

EMOJI_BY_MODE = {
    MODE_ONLINE: "🧠🌐",
    MODE_OFFLINE: "🧠💻",
}

# Router endpoint exposed to tools and shell integrations
OPENAI_BASE_URL = f"http://localhost:{LISTEN_PORT}/v1"


def run_cmd(cmd):
    try:
        subprocess.run(cmd, check=False)
    except Exception as e:
        print(f"⚠️ Failed to run command {cmd}: {e}")


def _as_path_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [Path(v) for v in value]
    return [Path(value)]


def sync_models():
    """Replicates your ai-sync logic: flat symlinks with name cleaning."""
    if LMS_CACHE is not None:
        sources = _as_path_list(LMS_CACHE)
    else:
        sources = list(DEFAULT_MODEL_SOURCES)
        for p in _as_path_list(LMS_CACHE_EXTRA):
            if p not in sources:
                sources.append(p)

    print("🔄 Syncing models from:")
    for src in sources:
        if src.is_dir():
            print(f"  - {src}")
        else:
            print(f"  - {src} (missing)")

    AI_MODELS.mkdir(parents=True, exist_ok=True)

    # Remove old symlinks
    for link in AI_MODELS.glob("*.gguf"):
        if link.is_symlink():
            link.unlink()

    # Find and link new ones
    found = 0
    linked = 0
    for source in sources:
        if not source.is_dir():
            continue
        for gguf_path in source.rglob("*.gguf"):
            found += 1
            model_dir_name = gguf_path.parent.name
            clean_name = model_dir_name.replace("-GGUF", "").replace("-gguf", "")
            link_path = AI_MODELS / f"{clean_name}.gguf"

            try:
                os.symlink(gguf_path, link_path)
                linked += 1
            except FileExistsError:
                pass

    if found == 0:
        print("⚠️ No .gguf models found in any configured source.")
    print(f"✅ Sync complete. Linked {linked} model(s) into {AI_MODELS}")


def notify_mode_switch(mode, is_startup):
    title = "AI Router mode changed"
    if is_startup:
        title = f"{title} (startup)"

    prefix = "Startup: " if is_startup else ""
    body = (
        f"{prefix}Online mode: remote self-hosted cluster reachable."
        if mode == MODE_ONLINE
        else f"{prefix}Offline mode: using local llama.cpp service."
    )

    try:
        subprocess.run(["notify-send", title, body], check=False)
    except Exception as e:
        print(f"⚠️ notify-send failed: {e}")


def write_shell_env(mode):
    max_tokens = TOKENS_BY_MODE[mode]
    ROUTER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    content = (
        "#!/bin/sh\n"
        "# Generated by ai-router.py. Do not edit manually.\n"
        f'export AI_CONTEXT_MODE="{mode}"\n'
        f'export AI_MAX_TOKENS="{max_tokens}"\n'
        f'export OPENAI_BASE_URL="{OPENAI_BASE_URL}"\n'
    )

    try:
        ENV_PATH.write_text(content, encoding="utf-8")
        os.chmod(ENV_PATH, 0o644)
    except Exception as e:
        print(f"⚠️ Failed to write shell env file {ENV_PATH}: {e}")

    try:
        STATUS_ICON_PATH.write_text(EMOJI_BY_MODE[mode], encoding="utf-8")
    except Exception as e:
        print(f"⚠️ Failed to write status icon {STATUS_ICON_PATH}: {e}")


def _update_ai_router_model_in_provider(
    provider, max_tokens, max_output_tokens, max_completion_tokens
):
    models = provider.get("available_models")
    if not isinstance(models, list):
        return False

    changed = False
    for model in models:
        if not isinstance(model, dict):
            continue
        if model.get("name") == ROUTER_MODEL_NAME:
            if model.get("max_tokens") != max_tokens:
                model["max_tokens"] = max_tokens
                changed = True
            if model.get("max_output_tokens") != max_output_tokens:
                model["max_output_tokens"] = max_output_tokens
                changed = True
            if model.get("max_completion_tokens") != max_completion_tokens:
                model["max_completion_tokens"] = max_completion_tokens
                changed = True
    return changed


def update_zed_config(mode):
    """
    Update ~/.config/zed/settings.json:
    - Find openai_compatible provider with ai-router-model
    - Set max_tokens, max_output_tokens, max_completion_tokens
      online: 131072/16384/8192, offline: 32768/8192/4096
    """
    max_tokens = TOKENS_BY_MODE[mode]
    max_output_tokens = MAX_OUTPUT_TOKENS_BY_MODE[mode]
    max_completion_tokens = MAX_COMPLETION_TOKENS_BY_MODE[mode]

    if not ZED_SETTINGS_PATH.is_file():
        print(f"ℹ️ Zed settings not found at {ZED_SETTINGS_PATH}, skipping.")
        return

    try:
        raw_text = ZED_SETTINGS_PATH.read_text(encoding="utf-8")
    except Exception as e:
        print(f"⚠️ Failed to read Zed settings at {ZED_SETTINGS_PATH}: {e}")
        return

    try:
        data = json.loads(raw_text)
    except Exception:
        sanitized = raw_text
        for _ in range(5):
            sanitized = re.sub(r",\s*([}\]])", r"\1", sanitized)
        try:
            data = json.loads(sanitized)
            print("ℹ️ Parsed Zed settings after removing trailing commas.")
        except Exception as e2:
            print(f"⚠️ Failed to parse Zed settings at {ZED_SETTINGS_PATH}: {e2}")
            return

    changed = False

    # Typical structure:
    # language_models.provider.openai_compatible.available_models
    # Alternate structure:
    # language_models.openai_compatible.<provider>.available_models
    lm = data.get("language_models")
    if isinstance(lm, dict):
        provider = lm.get("provider")
        if isinstance(provider, dict):
            oac = provider.get("openai_compatible")
            if isinstance(oac, list):
                for p in oac:
                    if isinstance(p, dict):
                        changed = (
                            _update_ai_router_model_in_provider(
                                p, max_tokens, max_output_tokens, max_completion_tokens
                            )
                            or changed
                        )
            elif isinstance(oac, dict):
                changed = (
                    _update_ai_router_model_in_provider(
                        oac, max_tokens, max_output_tokens, max_completion_tokens
                    )
                    or changed
                )

        oac_alt = lm.get("openai_compatible")
        if isinstance(oac_alt, dict):
            for _, provider_cfg in oac_alt.items():
                if isinstance(provider_cfg, dict):
                    changed = (
                        _update_ai_router_model_in_provider(
                            provider_cfg,
                            max_tokens,
                            max_output_tokens,
                            max_completion_tokens,
                        )
                        or changed
                    )
        elif isinstance(oac_alt, list):
            for p in oac_alt:
                if isinstance(p, dict):
                    changed = (
                        _update_ai_router_model_in_provider(
                            p, max_tokens, max_output_tokens, max_completion_tokens
                        )
                        or changed
                    )

    if not changed:
        print("ℹ️ No Zed ai-router-model entry found/changed.")
        return

    try:
        ZED_SETTINGS_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(
            f"✅ Updated Zed ai-router-model token limits to "
            f"max_tokens={max_tokens}, max_output_tokens={max_output_tokens}, "
            f"max_completion_tokens={max_completion_tokens} ({mode})."
        )
    except Exception as e:
        print(f"⚠️ Failed writing Zed settings at {ZED_SETTINGS_PATH}: {e}")


def apply_mode(mode, is_startup):
    """
    Apply side effects for mode transitions:
    - shell env
    - status icon
    - zed settings
    - desktop notification
    """
    write_shell_env(mode)
    update_zed_config(mode)
    notify_mode_switch(mode, is_startup)


def monitor_connectivity():
    """
    Background thread to:
    - flip local llama-server on/off
    - sync workspace mode integrations (only on state changes)
    """
    print("🌐 Connectivity monitor started...")
    last_remote_up = None
    success_streak = 0
    failure_streak = 0

    while True:
        current_remote_up = False
        reason = None
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=HEALTH_CHECK_TIMEOUT) as r:
                code = r.getcode()
                if code == 200:
                    current_remote_up = True
                    reason = "health check OK (200)"
                else:
                    reason = f"health check returned {code}"
        except urllib.error.HTTPError as e:
            reason = f"health check HTTPError {e.code}"
            current_remote_up = False
        except urllib.error.URLError as e:
            reason = f"health check URLError: {e.reason}"
            current_remote_up = False
        except Exception as e:
            reason = f"health check error {type(e).__name__}: {e}"
            current_remote_up = False

        if current_remote_up:
            success_streak += 1
            failure_streak = 0
        else:
            failure_streak += 1
            success_streak = 0

        should_switch = False
        target_state = last_remote_up

        if last_remote_up is None:
            if success_streak >= HEALTH_CHECK_DEBOUNCE:
                should_switch = True
                target_state = True
            elif failure_streak >= HEALTH_CHECK_DEBOUNCE:
                should_switch = True
                target_state = False
        elif last_remote_up is True and failure_streak >= HEALTH_CHECK_DEBOUNCE:
            should_switch = True
            target_state = False
        elif last_remote_up is False and success_streak >= HEALTH_CHECK_DEBOUNCE:
            should_switch = True
            target_state = True

        if should_switch:
            is_startup = last_remote_up is None
            if target_state:
                print(
                    "🌐 Remote self-hosted cluster reachable. Stopping local engine..."
                )
                print(f"🔎 Health check detail: {reason}")
                run_cmd(["systemctl", "--user", "stop", LOCAL_SERVICE])
                apply_mode(MODE_ONLINE, is_startup)
            else:
                print("📴 Remote cluster unreachable. Starting local engine...")
                print(f"🔎 Health check detail: {reason}")
                run_cmd(["systemctl", "--user", "start", LOCAL_SERVICE])
                apply_mode(MODE_OFFLINE, is_startup)

            last_remote_up = target_state

        time.sleep(30)


class SoairoProxy(BaseHTTPRequestHandler):
    def is_remote_up(self):
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=HEALTH_CHECK_TIMEOUT) as r:
                return r.getcode() == 200
        except Exception:
            return False

    def do_POST(self):
        is_up = self.is_remote_up()
        target_base = REMOTE_URL if is_up else LOCAL_URL
        target_model = REMOTE_MODEL if is_up else LOCAL_MODEL
        target_key = REMOTE_API_KEY if is_up else LOCAL_API_KEY

        path_suffix = self.path.split("/v1")[-1]
        full_url = target_base.rstrip("/") + path_suffix

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            data = json.loads(body)
            data["model"] = target_model
            body = json.dumps(data).encode("utf-8")
        except Exception:
            pass

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {target_key}",
            "User-Agent": f"SOAIRO-Router/{VERSION}",
        }

        proxy_req = urllib.request.Request(
            full_url,
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(proxy_req) as response:
                self.send_response(response.status)
                for key, val in response.getheaders():
                    if key.lower() not in ["transfer-encoding", "content-length"]:
                        self.send_header(key, val)
                self.end_headers()
                while True:
                    chunk = response.read(64)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except urllib.error.HTTPError as e:
            self.send_error(e.code, f"Backend Error: {e.read().decode()}")
        except Exception as e:
            self.send_error(500, str(e))

    def do_GET(self):
        if "/models" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            resp = {"data": [{"id": ROUTER_MODEL_NAME, "object": "model"}]}
            self.wfile.write(json.dumps(resp).encode())
        else:
            self.send_error(404)


if __name__ == "__main__":
    # 1. Initial Sync
    sync_models()

    # 2. Start Connectivity Monitor Thread
    monitor_thread = threading.Thread(target=monitor_connectivity, daemon=True)
    monitor_thread.start()

    # 3. Start Proxy Server
    print(f"--- SOAIRO {VERSION} (online/offline workspace sync ready) ---")
    print(f"Listening on: http://localhost:{LISTEN_PORT}")
    httpd = ThreadingHTTPServer(("127.0.0.1", LISTEN_PORT), SoairoProxy)
    httpd.serve_forever()
