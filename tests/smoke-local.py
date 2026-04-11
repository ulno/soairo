#!/usr/bin/env python3
"""
SOAIRO local smoke test

What it does:
1. Finds a preferred local GGUF model
   - prefers Qwen3.5-35B-A3B
   - otherwise falls back to the first available GGUF
2. Ensures the model is available in ~/.local/share/ai-models
3. Selects the local SOAIRO route
4. Starts/restarts:
   - llama-local.service
   - soairo.service
5. Waits for readiness
6. Shows SOAIRO status
7. Sends a tiny local query through the router
8. Stops services again unless --keep-running is used

This script is intentionally lightweight and uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()

SOAIRO_CMD_CANDIDATES = [
    shutil.which("soairo"),
    str((Path(__file__).resolve().parents[1] / "soairo")),
]

AI_MODELS_DIR = HOME / ".local" / "share" / "ai-models"
SEARCH_DIRS = [
    AI_MODELS_DIR,
    HOME / ".cache" / "lm-studio" / "models",
    HOME / ".cache" / "lm-studio" / "hub" / "models",
    HOME / ".lmstudio" / "models",
    HOME / ".lmstudio" / "hub" / "models",
]

PREFERRED_MODEL_HINTS = [
    "Qwen3.5-35B-A3B.gguf",
    "Qwen3.5-35B-A3B",
    "qwen3.5-35b-a3b",
]

ROUTER_URL = "http://127.0.0.1:8084/v1"
LOCAL_MODELS_URL = "http://127.0.0.1:8083/v1/models"
ROUTER_MODELS_URL = "http://127.0.0.1:8084/v1/models"


def log(msg: str) -> None:
    print(msg)


def warn(msg: str) -> None:
    print(f"⚠️ {msg}", file=sys.stderr)


def fail(msg: str, code: int = 1) -> None:
    print(f"❌ {msg}", file=sys.stderr)
    raise SystemExit(code)


def run(
    cmd: list[str],
    check: bool = True,
    capture_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    log(f"[RUN] {' '.join(cmd)}")
    return subprocess.run(
        cmd,
        check=check,
        capture_output=capture_output,
        text=True,
    )


def systemctl_user(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return run(["systemctl", "--user", *args], check=check)


def service_is_active(name: str) -> bool:
    result = subprocess.run(
        ["systemctl", "--user", "is-active", "--quiet", name],
        check=False,
    )
    return result.returncode == 0


def find_soairo() -> str:
    for candidate in SOAIRO_CMD_CANDIDATES:
        if not candidate:
            continue
        path = Path(candidate)
        if path.exists() and os.access(path, os.X_OK):
            return str(path)
    fail("Could not find executable 'soairo' in PATH or repository root.")
    raise AssertionError


def fetch_json(url: str, timeout: float = 5.0) -> dict:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def post_json(url: str, payload: dict, timeout: float = 20.0) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def wait_for_url(url: str, timeout: float, interval: float = 2.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            fetch_json(url, timeout=5.0)
            return True
        except Exception:
            time.sleep(interval)
    return False


def discover_models() -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()

    for root in SEARCH_DIRS:
        if not root.is_dir():
            continue
        for path in root.rglob("*.gguf"):
            if path not in seen:
                seen.add(path)
                found.append(path)

    return found


def choose_model(models: list[Path], override: str | None) -> Path:
    if override:
        override_path = Path(os.path.expanduser(override))
        if override_path.is_file():
            return override_path

        for model in models:
            if override.lower() in model.name.lower():
                return model

        fail(f"Requested model override not found: {override}", 1)

    for hint in PREFERRED_MODEL_HINTS:
        for model in models:
            if hint.lower() in model.name.lower():
                return model

    for model in models:
        if "qwen" in model.name.lower():
            return model

    if models:
        return models[0]

    fail("No local GGUF models found in known search directories.", 1)
    raise AssertionError


def ensure_ai_models_symlink(model_path: Path) -> Path:
    AI_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    link_name = AI_MODELS_DIR / model_path.name
    if link_name.exists() or link_name.is_symlink():
        if link_name.is_symlink() and link_name.resolve() == model_path.resolve():
            return link_name
        link_name.unlink()
    os.symlink(model_path, link_name)
    return link_name


def show_search_dirs() -> None:
    log("Model search directories:")
    for root in SEARCH_DIRS:
        suffix = "" if root.is_dir() else " (missing)"
        log(f"  - {root}{suffix}")


def run_soairo_status(soairo: str) -> None:
    try:
        run([soairo, "status"], check=False)
    except Exception as e:
        warn(f"Failed to run 'soairo status': {e}")


def select_local_route(soairo: str) -> None:
    run([soairo, "local"], check=True)


def run_test_query(timeout: float) -> str:
    payload = {
        "model": "ai-router-model",
        "messages": [
            {"role": "system", "content": "You MUST respond with exactly: OK"},
            {"role": "user", "content": "Say OK"},
        ],
        "max_tokens": 1024,
        "temperature": 0,
    }
    data = post_json(f"{ROUTER_URL}/chat/completions", payload, timeout=timeout)
    try:
        return str(data["choices"][0]["message"]["content"]).strip()
    except Exception:
        return json.dumps(data, ensure_ascii=False, indent=2)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SOAIRO local smoke test",
    )
    parser.add_argument(
        "--model",
        help="Optional model path or substring override.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=180.0,
        help="Startup/query timeout in seconds (default: 180).",
    )
    parser.add_argument(
        "--keep-running",
        action="store_true",
        help="Do not stop services after the smoke test.",
    )
    parser.add_argument(
        "--status-only",
        action="store_true",
        help="Only show status and readiness checks, do not send a query.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    soairo = find_soairo()

    show_search_dirs()
    models = discover_models()
    if not models:
        fail("No GGUF models found in any known directory.", 1)

    chosen = choose_model(models, args.model)
    log(f"Selected model source: {chosen}")

    linked = ensure_ai_models_symlink(chosen)
    log(f"Ensured local ai-models symlink: {linked}")

    soairo_was_active = service_is_active("soairo.service")
    llama_was_active = service_is_active("llama-local.service")

    started_soairo = False
    started_llama = False

    try:
        log("Selecting local route...")
        select_local_route(soairo)

        if not llama_was_active:
            log("Starting llama-local.service...")
            systemctl_user("start", "llama-local.service")
            started_llama = True
        else:
            log("Restarting llama-local.service...")
            systemctl_user("restart", "llama-local.service")

        if not soairo_was_active:
            log("Starting soairo.service...")
            systemctl_user("start", "soairo.service")
            started_soairo = True
        else:
            log("Restarting soairo.service...")
            systemctl_user("restart", "soairo.service")

        log("Waiting for local llama models endpoint...")
        if not wait_for_url(LOCAL_MODELS_URL, timeout=args.timeout):
            fail("Local llama models endpoint did not become ready in time.", 2)

        log("Waiting for SOAIRO router endpoint...")
        if not wait_for_url(ROUTER_MODELS_URL, timeout=args.timeout):
            fail("SOAIRO router endpoint did not become ready in time.", 3)

        log("")
        log("=== SOAIRO STATUS ===")
        run_soairo_status(soairo)

        if not args.status_only:
            log("")
            log("=== TEST QUERY ===")
            reply = run_test_query(timeout=args.timeout)
            log(f"Reply: {reply}")
            if not reply:
                fail("Query returned an empty response.", 4)

        log("")
        log("✅ Smoke test passed.")
        return 0

    finally:
        if not args.keep_running:
            log("")
            log("=== CLEANUP ===")
            if started_soairo:
                try:
                    systemctl_user("stop", "soairo.service", check=False)
                except Exception as e:
                    warn(f"Failed to stop soairo.service: {e}")
            if started_llama:
                try:
                    systemctl_user("stop", "llama-local.service", check=False)
                except Exception as e:
                    warn(f"Failed to stop llama-local.service: {e}")


if __name__ == "__main__":
    raise SystemExit(main())
