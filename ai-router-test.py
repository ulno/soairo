#!/usr/bin/env python3
import argparse
import importlib.util
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "ai-router"
CONFIG_PATH = CONFIG_DIR / "config.py"
LEGACY_CONFIG_PATH = Path.home() / ".local" / "ai-router" / "config.py"
ZED_SETTINGS_PATH = Path.home() / ".config" / "zed" / "settings.json"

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

TOKENS_BY_MODE = {
    "online": 131072,
    "offline": 32768,
}


def load_config():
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
    return config


def mask_secret(value):
    if not value:
        return "(empty)"
    value = str(value)
    if len(value) <= 4:
        return "****"
    return f"{'*' * (len(value) - 4)}{value[-4:]}"


def fetch_json(url, headers=None, timeout=5):
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def check_health(url, timeout=2.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.getcode() == 200
    except Exception:
        return False


def print_section(title):
    print(f"\n== {title} ==")


def load_zed_settings():
    if not ZED_SETTINGS_PATH.is_file():
        return None, f"Zed settings not found at {ZED_SETTINGS_PATH}"
    try:
        raw_text = ZED_SETTINGS_PATH.read_text(encoding="utf-8")
    except Exception as e:
        return None, f"Failed to read Zed settings: {e}"

    try:
        return json.loads(raw_text), None
    except Exception:
        sanitized = raw_text
        for _ in range(5):
            sanitized = re.sub(r",\s*([}\]])", r"\1", sanitized)
        try:
            return json.loads(sanitized), None
        except Exception as e2:
            return None, f"Failed to parse Zed settings: {e2}"


def find_zed_model_entry(data, model_name):
    def search_provider(provider):
        if not isinstance(provider, dict):
            return None
        models = provider.get("available_models")
        if not isinstance(models, list):
            return None
        for model in models:
            if isinstance(model, dict) and model.get("name") == model_name:
                return model
        return None

    lm = data.get("language_models")
    if isinstance(lm, dict):
        # Newer layout: language_models.provider.openai_compatible
        provider = lm.get("provider")
        if isinstance(provider, dict):
            oac = provider.get("openai_compatible")
            if isinstance(oac, list):
                for p in oac:
                    found = search_provider(p)
                    if found:
                        return found
            elif isinstance(oac, dict):
                found = search_provider(oac)
                if found:
                    return found

        # Alternate layout: language_models.openai_compatible
        oac2 = lm.get("openai_compatible")
        if isinstance(oac2, dict):
            for _, provider_cfg in oac2.items():
                found = search_provider(provider_cfg)
                if found:
                    return found
        elif isinstance(oac2, list):
            for p in oac2:
                found = search_provider(p)
                if found:
                    return found

    return None


def show_config(config, router_url):
    print_section("Configuration")
    print(f"SOAIRO_VERSION: {VERSION}")
    print(f"LISTEN_PORT: {config.LISTEN_PORT}")
    print(f"REMOTE_URL: {config.REMOTE_URL}")
    print(f"REMOTE_MODEL: {config.REMOTE_MODEL}")
    print(f"REMOTE_API_KEY: {mask_secret(config.REMOTE_API_KEY)}")
    print(f"HEALTH_URL: {config.HEALTH_URL}")
    print(f"LOCAL_URL: {config.LOCAL_URL}")
    print(f"LOCAL_MODEL: {config.LOCAL_MODEL}")
    print(f"LOCAL_API_KEY: {mask_secret(config.LOCAL_API_KEY)}")
    print(f"LOCAL_SERVICE: {config.LOCAL_SERVICE}")
    print(f"LMS_CACHE: {config.LMS_CACHE}")
    print(f"AI_MODELS: {config.AI_MODELS}")
    print(
        f"ROUTER_MODEL_NAME: {getattr(config, 'ROUTER_MODEL_NAME', 'ai-router-model')}"
    )
    print(f"ROUTER_URL: {router_url}")


def show_status(config, router_model_name):
    print_section("Connectivity Status")
    remote_up = check_health(config.HEALTH_URL, timeout=2.0)
    local_up = check_health(config.LOCAL_URL.rstrip("/") + "/models", timeout=2.0)

    mode = "online" if remote_up else "offline"
    context_size = TOKENS_BY_MODE[mode]

    print(
        f"Remote health: {'online' if remote_up else 'offline'} ({config.HEALTH_URL})"
    )
    print(
        f"Local models endpoint: {'online' if local_up else 'offline'} ({config.LOCAL_URL})"
    )
    print(f"Selected context size: {context_size} ({mode})")

    zed_data, zed_err = load_zed_settings()
    if zed_err:
        print(f"Zed settings: {zed_err}")
        return

    model_entry = find_zed_model_entry(zed_data, router_model_name)
    if model_entry:
        print("Zed model entry excerpt:")
        print(json.dumps(model_entry, ensure_ascii=False, indent=2))
    else:
        print(f"Zed model entry not found: {router_model_name}")


def show_routing(config):
    print_section("Routing Decision")
    remote_up = check_health(config.HEALTH_URL, timeout=2.0)
    if remote_up:
        target = config.REMOTE_URL
        model = config.REMOTE_MODEL
        mode = "online"
        key = mask_secret(config.REMOTE_API_KEY)
    else:
        target = config.LOCAL_URL
        model = config.LOCAL_MODEL
        mode = "offline"
        key = mask_secret(config.LOCAL_API_KEY)

    print(f"Mode: {mode}")
    print(f"Target URL: {target}")
    print(f"Target model: {model}")
    print(f"Auth: {key}")


def show_models(config, router_url):
    print_section("Models")

    def summarize(payload):
        if not isinstance(payload, dict):
            return None, ["(unexpected response type)"]
        models = payload.get("data")
        if not isinstance(models, list):
            return None, ["(missing data list)"]
        lines = []
        for model in models:
            if not isinstance(model, dict):
                lines.append("- (invalid model entry)")
                continue
            model_id = model.get("id", "(no id)")
            status = model.get("status")
            status_val = status.get("value") if isinstance(status, dict) else None
            owned_by = model.get("owned_by")
            extras = []
            if status_val:
                extras.append(status_val)
            if owned_by:
                extras.append(f"owned_by={owned_by}")
            suffix = f" ({', '.join(extras)})" if extras else ""
            lines.append(f"- {model_id}{suffix}")
        return len(models), lines

    def display(label, fetcher, error_hint=None):
        try:
            payload = fetcher()
        except Exception as e:
            hint = f" {error_hint}" if error_hint else ""
            print(f"{label}: offline/error ({e}){hint}")
            return
        count, lines = summarize(payload)
        if count is None:
            print(f"{label}: unexpected response")
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return
        print(f"{label}: {count} model(s)")
        for line in lines:
            print(f"  {line}")

    display(
        "Router /v1/models",
        lambda: fetch_json(router_url.rstrip("/") + "/models", timeout=3),
    )
    display(
        "Local /v1/models",
        lambda: fetch_json(
            config.LOCAL_URL.rstrip("/") + "/models",
            headers={"Authorization": f"Bearer {config.LOCAL_API_KEY}"},
            timeout=3,
        ),
        error_hint="(expected if local server is stopped in online mode)",
    )
    display(
        "Remote /v1/models",
        lambda: fetch_json(
            config.REMOTE_URL.rstrip("/") + "/models",
            headers={"Authorization": f"Bearer {config.REMOTE_API_KEY}"},
            timeout=3,
        ),
    )


def send_chat(router_url, message, model, max_tokens, timeout, raw):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": message}],
        "max_tokens": max_tokens,
    }
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}

    req = urllib.request.Request(
        router_url.rstrip("/") + "/chat/completions",
        data=body,
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.stderr.write(f"Chat request failed: {e.code} {e.read().decode()}\n")
        return
    except Exception as e:
        sys.stderr.write(f"Chat request failed: {e}\n")
        return

    if raw:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    # Try to print the first message content
    try:
        content = data["choices"][0]["message"]["content"]
        print_section("Chat Response")
        print(content)
    except Exception:
        print_section("Chat Response (raw)")
        print(json.dumps(data, ensure_ascii=False, indent=2))


def parse_args():
    parser = argparse.ArgumentParser(
        description="ai-router tester: config, status, routing, and chat",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show connectivity and routing status.",
    )
    parser.add_argument(
        "--models",
        action="store_true",
        help="Show router/local/remote model listings.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Show all sections (default when no flags are provided).",
    )
    parser.add_argument(
        "--chat",
        metavar="MESSAGE",
        help="Send a chat completion request via the router.",
    )
    parser.add_argument(
        "--chat-model",
        default="ai-router-model",
        help="Model name to send in chat request (defaults to config ROUTER_MODEL_NAME).",
    )
    parser.add_argument(
        "--chat-max-tokens",
        type=int,
        default=256,
        help="max_tokens for chat request.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Timeout (seconds) for HTTP requests.",
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="Print raw JSON response for chat request.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    config = load_config()
    router_url = f"http://localhost:{config.LISTEN_PORT}/v1"
    router_model_name = getattr(config, "ROUTER_MODEL_NAME", "ai-router-model")
    if args.chat_model == "ai-router-model":
        args.chat_model = router_model_name

    want_status = args.status
    want_models = args.models
    want_all = args.all

    if not (want_status or want_models or args.chat or want_all):
        want_all = True

    if want_all and not args.chat:
        args.chat = "hello"

    if want_all:
        show_config(config, router_url)
        show_status(config, router_model_name)
        show_routing(config)
        show_models(config, router_url)
    else:
        if want_status:
            show_status(config, router_model_name)
            show_routing(config)
        if want_models:
            show_models(config, router_url)

    if args.chat:
        send_chat(
            router_url=router_url,
            message=args.chat,
            model=args.chat_model,
            max_tokens=args.chat_max_tokens,
            timeout=args.timeout,
            raw=args.raw,
        )


if __name__ == "__main__":
    main()
