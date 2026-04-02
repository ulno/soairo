# SOAIRO — Sovereign AI Router
> Pronounced "soh-eye-roh".

A lightweight Python router for mobile/self-hosted workflows: it proxies LLM API requests to a remote self-hosted inference cluster when reachable (**online mode**), and falls back to local `llama.cpp` when not reachable (**offline mode**).

It also synchronizes local model symlinks and updates workspace integration files so your editor/shell status follows connectivity changes automatically.

> Scope: this project is currently designed and documented for **single-user** setups.

---

## Table of Contents

1. [Overview](#overview)
2. [How Online/Offline Mode Works](#how-onlineoffline-mode-works)
3. [Features](#features)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Optional Integrations](#optional-integrations)
7. [Running & Service Management](#running--service-management)
8. [Use Cases](#use-cases)
9. [Known Limitations](#known-limitations)
10. [Security Notes](#security-notes)
11. [Uninstall](#uninstall)
12. [Systemd Units](#systemd-units)
13. [Troubleshooting](#troubleshooting)
14. [License](#license)

---

## Overview

`ai-router.py` runs an OpenAI-compatible proxy on **`http://localhost:8084/v1`**.

For each incoming request:

1. It checks `HEALTH_URL` for the remote self-hosted cluster.
2. If remote is reachable (**online**), requests are forwarded to `REMOTE_URL` using remote credentials/model.
3. If remote is unreachable (**offline**), requests are forwarded to `LOCAL_URL` using local credentials/model.

At startup, it also syncs all `*.gguf` models into:

- destination: `~/.local/share/ai-models` (flat symlink layout)

**Search behavior:**

- If `LMS_CACHE` is set in `~/.config/ai-router/config.py`, SOAIRO scans **only** that path.
- If `LMS_CACHE` is `None`/not set, SOAIRO scans the defaults:
  - `~/.cache/lm-studio/models`
  - `~/.cache/lm-studio/hub/models`
  - `~/.lmstudio/models`
  - `~/.lmstudio/hub/models`
- If `LMS_CACHE_EXTRA` is provided, those paths are also scanned (only when `LMS_CACHE` is not set).

If no `*.gguf` files are found, the sync log will explicitly report that nothing was linked.

---

## How Online/Offline Mode Works

A background monitor thread checks remote health periodically and only reacts on **state changes** (online ↔ offline).  
It uses a configurable timeout and debounce to avoid flapping:

- `HEALTH_CHECK_TIMEOUT` (default `3.0s`)
- `HEALTH_CHECK_DEBOUNCE` (default `2` consecutive checks required before switching mode)

On each accepted mode change it:

- Starts/stops local `llama-local.service`
- Updates Zed model token limits (if configured)
- Writes shell exports to `~/.local/share/ai-router/env.sh`
- Writes an emoji status icon to `~/.local/share/ai-router/status_icon`
- Sends a desktop notification via `notify-send`

### Mode values

- **online** (remote reachable):
  - token limit: `131072`
  - status icon: `🧠🌐`
- **offline** (remote unreachable):
  - token limit: `32768`
  - status icon: `🧠💻`

---

## Features

- OpenAI-compatible local proxy endpoint
- Automatic remote↔local failover
- Online/offline context synchronization for workspace tools
- Zed settings synchronization for `ai-router-model`
- Shell environment export file generation
- Starship-ready status icon file generation
- Desktop notifications on mode switches
- Optional integration helpers for Zed, abc, and Starship
- User-level systemd installation/uninstallation workflow
- Reinstall-safe config handling (`config.py` is preserved by default)

---

## Installation

### Prerequisites (Arch/CachyOS focus)

- Python 3.9+
- user systemd (`systemctl --user`)
- `llama-server` available at `/usr/bin/llama-server`
- optional desktop notifications: `notify-send` (package: `libnotify`)
- optional: Zed, Starship, `uv`

### Install

```bash
git clone https://github.com/yourorg/ai-router.git
cd ai-router
chmod +x ./install-ai-router
./install-ai-router install
```

### Install with optional integration helpers

```bash
./install-ai-router install --with-zed --with-abc --with-starship
```

or

```bash
./install-ai-router install --with-all
```

### Install without auto-enabling service

```bash
./install-ai-router install --no-enable
```

### Restart local llama service after install (if active)

```bash
./install-ai-router install --restart-local
```

### Dry-run (preview without changes)

```bash
./install-ai-router install --dry-run
./install-ai-router install --with-all --dry-run
./install-ai-router uninstall --dry-run
```

---

## Use Cases

This project works especially well when you want one stable local endpoint while your connectivity changes:

- **Laptop + home lab/remote server**  
  Use remote self-hosted inference while online, with automatic fallback to local `llama.cpp` when disconnected.
- **Travel / intermittent Wi‑Fi**  
  Keep tooling pointed at `http://localhost:8084/v1` and let routing switch automatically.
- **Single-user local workflow unification**  
  Drive shell/editor integrations from one mode signal (`online`/`offline`) without changing app configs manually.

---

## Configuration

Runtime config is loaded from:

- `~/.config/ai-router/config.py`

Runtime sync files (env/status) are stored under `~/.local/share/ai-router/`.

On first install, this file is created from `config_template.py`.
On reinstall, existing config is **not overwritten**.

Typical variables:

| Variable | Description |
|---|---|
| `LISTEN_PORT` | Router listen port (default `8084`) |
| `ROUTER_MODEL_NAME` | Model name exposed by router `/v1/models` and used by Zed integration |
| `ZED_MAX_TOKENS_ONLINE` | Zed `max_tokens` in online mode (default `131072`) |
| `ZED_MAX_OUTPUT_TOKENS_ONLINE` | Zed `max_output_tokens` in online mode (default `16384`) |
| `ZED_MAX_COMPLETION_TOKENS_ONLINE` | Zed `max_completion_tokens` in online mode (default `32768`) |
| `ZED_MAX_TOKENS_OFFLINE` | Zed `max_tokens` in offline mode (default `32768`) |
| `ZED_MAX_OUTPUT_TOKENS_OFFLINE` | Zed `max_output_tokens` in offline mode (default `8192`) |
| `ZED_MAX_COMPLETION_TOKENS_OFFLINE` | Zed `max_completion_tokens` in offline mode (default `16384`) |
| `REMOTE_URL` | Remote OpenAI-compatible endpoint |
| `REMOTE_MODEL` | Remote model name |
| `REMOTE_API_KEY` | Remote API key |
| `HEALTH_URL` | Health endpoint used for connectivity state |
| `HEALTH_CHECK_TIMEOUT` | Health check timeout in seconds (default `3.0`) |
| `HEALTH_CHECK_DEBOUNCE` | Consecutive health checks required to switch modes (default `2`) |
| `LOCAL_URL` | Local llama-server endpoint (default `http://localhost:8083/v1`) |
| `LOCAL_MODEL` | Local model name |
| `LOCAL_API_KEY` | Local API key (often `"local"`) |
| `LOCAL_SERVICE` | Local systemd service name (`llama-local.service`) |
| `LMS_CACHE` | Source model cache path |
| `AI_MODELS` | Flattened symlink destination path |

---

## Optional Integrations

## 1) Zed integration

`ai-router.py` updates:

- `~/.config/zed/settings.json`

It searches OpenAI-compatible provider entries and updates model named:

- `ai-router-model`

Fields updated on mode switch (configurable via `ZED_MAX_*` in `~/.config/ai-router/config.py`):

- `max_tokens`
- `max_output_tokens`
- `max_completion_tokens`

Default values:
- online: `max_tokens=131072`, `max_output_tokens=16384`, `max_completion_tokens=32768`
- offline: `max_tokens=32768`, `max_output_tokens=8192`, `max_completion_tokens=16384`

If Zed settings or model entry are missing, router logs info and continues.

## 2) Shell sync

On mode changes, router writes:

- `~/.local/share/ai-router/env.sh`

with exports:

- `AI_CONTEXT_MODE`
- `AI_MAX_TOKENS`
- `OPENAI_BASE_URL`

You can source it in your shell startup:

```bash
[ -f "$HOME/.local/share/ai-router/env.sh" ] && . "$HOME/.local/share/ai-router/env.sh"
```

## 3) Starship sync

Router writes one emoji to:

- `~/.local/share/ai-router/status_icon`

Values:
- online: `🧠🌐`
- offline: `🧠💻`

Suggested Starship module:

```toml
[custom.ai_router_mode]
command = "cat ~/.local/share/ai-router/status_icon 2>/dev/null || true"
when = "test -f ~/.local/share/ai-router/status_icon"
format = "[$output ](bold green)"
```

Then include `custom.ai_router_mode` in your prompt format/order.

## 4) abc helper

Installer can print helper instructions and shell integration hints with `--with-abc`.

Recommended install command:

```bash
uv tool install --force "git+https://github.com/alestic/abc.git" --with "git+https://github.com/alestic/abc.git#subdirectory=abc_provider_openai"
```

`env.sh` exposes `OPENAI_BASE_URL` so abc/OpenAI-compatible tooling can use the local router endpoint.

---

## Running & Service Management

### Check status

```bash
systemctl --user status ai-router.service
```

### View logs

```bash
journalctl --user -u ai-router.service -f
journalctl --user -u llama-local.service -f
```

### Manual run (debug)

```bash
python3 ai-router.py
```

Endpoint:

- `http://localhost:8084/v1`

---

## Known Limitations

- Mode switching is health-check driven; unstable links can still cause occasional online/offline transitions.
- Local endpoint checks may show “connection refused” while online if local service is intentionally stopped.
- Zed integration is best-effort and depends on finding `ROUTER_MODEL_NAME` in supported settings structures.
- Notification delivery depends on a working desktop notification stack (`notify-send` + notification daemon).
- Current documentation and defaults target **single-user** setups.

---

## Security Notes

- Keep real API keys only in `~/.config/ai-router/config.py` (never commit them).
- Use restrictive permissions for your config file (recommended: user-readable only).
- Redact keys/URLs in logs or issue reports before sharing publicly.
- Treat shell/env integration files as local state, not secret storage.

---

## Tester Script

A helper script is provided at `ai-router-test.py` to inspect configuration, routing status, and to send a quick chat request.

Default behavior (no arguments):

- runs all sections (config, status, routing, models)
- sends a chat request with message `"hello"` (unless overridden by `--chat`)

Examples:

```bash
./ai-router-test.py
./ai-router-test.py --all
./ai-router-test.py --status
./ai-router-test.py --models
./ai-router-test.py --chat "hello"
./ai-router-test.py --chat "summarize router status" --raw
```

---

## Uninstall

Uninstall router files and user services:

```bash
./install-ai-router uninstall
```

Also remove `~/.config/ai-router/config.py`:

```bash
./install-ai-router uninstall --remove-config
```

Default uninstall behavior keeps config unless `--remove-config` is provided.

---

## Systemd Units

Installed under:

- `~/.config/systemd/user/ai-router.service`
- `~/.config/systemd/user/llama-local.service`

`ai-router.service` runs:

- `%h/.local/bin/ai-router.py`

`llama-local.service` is managed by router connectivity logic and used for offline local inference.

---

## Troubleshooting

- **Config missing error**  
  Ensure `~/.config/ai-router/config.py` exists. Re-run install if needed.

- **No notifications**  
  Install `notify-send`/`libnotify`, ensure a user session notification daemon is active.

- **Zed not updating**  
  Verify `~/.config/zed/settings.json` exists and includes OpenAI-compatible provider model `ai-router-model`.

- **Shell vars not visible**  
  Source `~/.local/share/ai-router/env.sh` from your shell rc file and restart shell.

- **Service won’t start**  
  Check:
  - `journalctl --user -u ai-router.service -e`
  - Python path and permissions on `~/.local/bin/ai-router.py`
  - correctness of `config.py` values

---

## License

MIT License. See `LICENSE`.
