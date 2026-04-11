# SOAIRO — Sovereign AI Router

> Pronounced "soh-eye-roh".

SOAIRO is a small single-user Linux tool that gives you one stable local OpenAI-compatible endpoint while letting you manually switch between preconfigured **local** and **remote** models.

It is designed for self-hosted workflows where you want:

- one local endpoint for your tools: `http://localhost:8084/v1`
- a simple command to switch active routing
- local `llama.cpp` support for offline or on-device use
- remote self-hosted inference for larger models
- editor/shell integrations that stay in sync with the selected route

SOAIRO now uses a **unified architecture**:

- one main script: `soairo`
- one optional alias: `airo`
- one user service: `soairo.service`
- one local llama service: `llama-local.service`
- one config file: `~/.config/soairo/config.toml`
- one tracked template file in the repository: `config_template.toml`
- one runtime state directory: `~/.local/share/soairo/`

The older `ai-router` compatibility wrappers are now considered retired. Legacy wrapper files and migration artifacts are kept under `obsolete/`, typically with a `wrapper-` prefix. The canonical interface is `soairo`.

---

## Table of Contents

1. [Overview](#overview)
2. [How It Works](#how-it-works)
3. [Commands](#commands)
4. [Configuration](#configuration)
5. [Route Selection](#route-selection)
6. [Model Sync](#model-sync)
7. [Integrations](#integrations)
8. [Installation](#installation)
9. [Smoke Test](#smoke-test)
10. [Uninstall](#uninstall)
11. [Use Cases](#use-cases)
12. [Known Limitations](#known-limitations)
13. [Security Notes](#security-notes)
14. [Contributing](#contributing)
15. [License](#license)

---

## Overview

SOAIRO runs a local OpenAI-compatible router on:

- `http://localhost:8084/v1`

Your tools can always talk to that endpoint. SOAIRO then forwards requests to the currently selected route.

A route is a preconfigured model target, for example:

- a **local** `llama.cpp` model
- a **remote** self-hosted inference endpoint

Unlike the earlier auto-detection approach, SOAIRO is now primarily **manual-selection driven**:

- `soairo 0`
- `soairo 1`
- `soairo local`
- `soairo remote`

This makes behavior more predictable and easier to control.

When a **local** route is selected, SOAIRO:

1. syncs local model symlinks into `~/.local/share/ai-models`
2. resolves the configured local model
3. writes runtime files into `~/.local/share/soairo/`
4. restarts `llama-local.service`
5. updates shell/Zed/starship integration state
6. restarts `soairo.service` if needed

When a **remote** route is selected, SOAIRO:

1. updates runtime state
2. stops local llama service if appropriate
3. updates shell/Zed/starship integration state
4. routes requests to the configured remote endpoint

---

## How It Works

SOAIRO has two main runtime pieces:

### 1) `soairo.service`
This runs the local router daemon:

- listens on `127.0.0.1:8084`
- exposes an OpenAI-compatible API
- rewrites the incoming model to the selected route’s configured model
- forwards requests to the selected local or remote backend

### 2) `llama-local.service`
This runs local `llama.cpp` when a local route is selected.

It reads runtime files from:

- `~/.local/share/soairo/local-model.conf`
- `~/.local/share/soairo/llama-local.env`

This allows SOAIRO to switch local models by updating runtime files and restarting the service, without rewriting the unit file every time.

### Runtime state

SOAIRO stores mutable runtime state in:

- `~/.local/share/soairo/state.json`

This includes the selected route and current active model metadata.

---

## Commands

SOAIRO is a single command-line tool.

### Default behavior

With no arguments:

```bash
soairo
```

This behaves like:

```bash
soairo status
```

### Main commands

```bash
soairo status
soairo list
soairo models
soairo install
soairo uninstall
soairo router
soairo local
soairo remote
soairo suspend
soairo wakeup
soairo help
soairo 0
soairo 1
soairo 2
```

### Command summary

| Command | Meaning |
|---|---|
| `soairo` | Show status |
| `soairo status` | Show configuration, selected route, service state, and send a small test chat |
| `soairo list` | List configured routes |
| `soairo models` | Re-scan configured model directories and rebuild symlinks in `~/.local/share/ai-models` |
| `soairo install` | Install script, symlink, config, and systemd services |
| `soairo uninstall` | Remove installed files and services |
| `soairo router` | Run the local router daemon |
| `soairo local` | Select the route tagged/named `local` |
| `soairo remote` | Select the route tagged/named `remote` |
| `soairo suspend` | Stop `llama-local.service` and mark the local route as suspended so laptop suspend/hibernate can free model RAM |
| `soairo wakeup` | Re-check the active route and restart `llama-local.service` if the selected route is local and had been suspended |
| `soairo help` | Show the same command help as `soairo --help` |
| `soairo 0` | Select route index 0 |
| `soairo 1` | Select route index 1 |
| `soairo <name>` | Select route by configured name |

---

## Configuration

SOAIRO uses:

- `~/.config/soairo/config.toml`

This is the canonical config file.

### Config format

The config is TOML-based and supports multiple routes.

Typical top-level sections:

- `[global]`
- `[global.paths]`
- `[global.integrations]`
- `[[routes]]`

### Example structure

```toml
[global]
listen_host = "127.0.0.1"
listen_port = 8084
router_model_name = "ai-router-model"
default_route = "remote"
local_service = "llama-local.service"
health_check_timeout = 3.0

[global.paths]
ai_models = "~/.local/share/ai-models"
lms_cache = ""
lms_cache_extra = []

[global.integrations]
update_zed = true
write_env = true
write_status_icon = true
notify = true

# Useful powers of two for token configuration:
# 2**15 = 32768
# 2**16 = 65536
# 2**17 = 131072
# 2**18 = 262144

[[routes]]
name = "local"
kind = "local"
description = "Local llama.cpp route"
tags = ["local"]
model = "Qwen3.5-35B-A3B"
max_tokens = 32768
max_output_tokens = 8192
max_completion_tokens = 16384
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
max_tokens = 131072
max_output_tokens = 16384
max_completion_tokens = 32768
url = "https://your-remote.example.com/v1"
api_key = "env:SOAIRO_REMOTE_API_KEY"
health_url = "https://your-remote.example.com/health"
```

### Important config fields

| Field | Meaning |
|---|---|
| `listen_host` | Local bind host for the router |
| `listen_port` | Local bind port for the router |
| `router_model_name` | Model name exposed by router `/v1/models` |
| `default_route` | Route selected if no runtime state exists |
| `local_service` | User systemd service name for local llama |
| `ai_models` | Flat symlink destination for local GGUF models |
| `lms_cache` | If set, only this path is scanned for GGUF files |
| `lms_cache_extra` | Extra model search paths when `lms_cache` is empty |
| `update_zed` | Whether to update Zed settings on route switch |
| `write_env` | Whether to write shell env file |
| `write_status_icon` | Whether to write starship status icon |
| `notify` | Whether to send desktop notifications |

Per-route token settings now live directly inside each `[[routes]]` entry instead of global Zed mode sections.

### Route fields

| Field | Meaning |
|---|---|
| `name` | Unique route name |
| `kind` | `local` or `remote` |
| `description` | Human-readable description |
| `tags` | Optional aliases like `local` or `remote` |
| `model` | Model name used by the route |
| `max_tokens` | Zed/router context size associated with this route |
| `max_output_tokens` | Zed output token limit associated with this route |
| `max_completion_tokens` | Zed completion token limit associated with this route |
| `url` | OpenAI-compatible backend URL |
| `api_key` | API key or `env:VAR_NAME` |
| `health_url` | Optional health endpoint for remote routes |
| `local_model_file` | Optional explicit GGUF file path for local routes |
| `local_model_alias` | Alias passed to local llama server |

---

## Route Selection

SOAIRO supports selection by:

- numeric index
- route name
- route tag
- `local`
- `remote`

### Examples

```bash
soairo 0
soairo 1
soairo local
soairo remote
soairo office
```

### What happens on selection

When you select a route, SOAIRO:

1. writes the selected route into runtime state
2. updates shell env
3. updates starship status icon
4. updates Zed token limits
5. if local:
   - resolves the local model file
   - writes local runtime files
   - restarts `llama-local.service`
6. restarts `soairo.service` if active
7. waits for the selected route to become ready
8. shows status automatically after the switch

This post-switch status display is intentional: it helps trigger model loading and gives immediate feedback that the selected route is actually usable.

### Starship status icon

SOAIRO now writes a compact route indicator to:

- `~/.local/share/soairo/status_icon`

The format is:

- `🧠0`
- `🧠1`
- `🧠2`

This shows the selected route index.

---

## Model Sync

SOAIRO creates flat symlinks for local GGUF models in:

- `~/.local/share/ai-models`

### Search behavior

If `lms_cache` is set in config, SOAIRO scans **only** that path.

If `lms_cache` is empty, SOAIRO scans these defaults:

- `~/.cache/lm-studio/models`
- `~/.cache/lm-studio/hub/models`
- `~/.lmstudio/models`
- `~/.lmstudio/hub/models`

If `lms_cache_extra` is provided, those paths are also scanned.

### Notes

- Some LM Studio directories contain metadata only.
- SOAIRO only links actual `*.gguf` files.
- If no GGUF files are found, SOAIRO reports that explicitly.

---

## Integrations

### 1) Shell env sync

SOAIRO writes:

- `~/.local/share/soairo/env.sh`

with exports like:

```bash
export AI_CONTEXT_MODE="online"
export AI_MAX_TOKENS="131072"
export OPENAI_BASE_URL="http://localhost:8084/v1"
export OPENAI_API_KEY="local"
```

You can source it in your shell startup:

```bash
[ -f "$HOME/.local/share/soairo/env.sh" ] && . "$HOME/.local/share/soairo/env.sh"
```

### 2) Zed integration

SOAIRO updates:

- `~/.config/zed/settings.json`

It looks for the configured router model name (usually `ai-router-model`) and updates:

- `max_tokens`
- `max_output_tokens`
- `max_completion_tokens`

using the values configured on the currently selected `[[routes]]` entry.

Zed parsing is tolerant of trailing commas.

### 3) Starship integration

Put your Starship configuration in:

- `~/.config/starship.toml`

SOAIRO writes the current route indicator to:

- `~/.local/share/soairo/status_icon`

A minimal Starship module is:

```toml
[custom.soairo_mode]
command = "cat ~/.local/share/soairo/status_icon 2>/dev/null || true"
when = "test -f ~/.local/share/soairo/status_icon"
format = "[$output ](bold green)"
```

Then include `custom.soairo_mode` in your prompt format/order.

### 4) abc shell integration

SOAIRO includes a helper script:

- `setup-abc-shell`

It is intended to:

1. install/update `abc` and the OpenAI provider via `uv`
2. run `abc_setup` interactively
3. ask you to accept the default setup prompts
4. add SOAIRO-related exports to `~/.bashrc`
5. update `~/.config/abc/config` so abc uses the local SOAIRO router

The shell exports added are:

```bash
# local ai (for example for abc ai shell) - from soairo
export OPENAI_BASE_URL="http://localhost:8084/v1"
export OPENAI_API_KEY="local"
```

The abc config is adjusted to use:

```ini
[default]
provider = openai
model = ai-router-model
api_key = local
```

This keeps abc pointed at the currently selected SOAIRO route through the local router endpoint.

---

## Installation

### Requirements

- Linux with `systemd --user`
- Python 3.11+
- `llama-server` installed at `/usr/bin/llama-server`
- optional:
  - `notify-send`
  - Zed
  - Starship
  - `uv` for abc shell integration

### Install

From the repository root:

```bash
chmod +x ./soairo
./soairo install
```

This installs:

- `~/.local/bin/soairo`
- `~/.local/bin/airo` → symlink to `soairo`
- `~/.config/soairo/config.toml` (if missing, copied from `config_template.toml`)
- `~/.config/systemd/user/soairo.service`
- `~/.config/systemd/user/llama-local.service`

It also:

- syncs local models
- reloads systemd user units
- enables and starts `soairo.service`

If you use Starship, put the prompt configuration into:

- `~/.config/starship.toml`

and point it at:

- `~/.local/share/soairo/status_icon`

using the `custom.soairo_mode` module described in the Starship integration section above.

### Optional abc shell setup

After installation, you can run:

```bash
./setup-abc-shell
```

This helps configure abc to use SOAIRO through the local router endpoint.

### After install

Check status:

```bash
soairo status
```

List routes:

```bash
soairo list
```

Switch route:

```bash
soairo local
soairo remote
soairo 0
soairo 1
```

Suspend local llama service before laptop suspend/hibernate:

```bash
soairo suspend
```

Wake it up again afterwards if the active route is still local:

```bash
soairo wakeup
```

Show command help:

```bash
soairo help
```

---

## Smoke Test

A lightweight local smoke test is available at:

- `tests/smoke-local.py`

It is intended to verify a local route end-to-end by:

1. re-running `soairo models` to refresh local GGUF symlinks
2. finding a suitable local GGUF model
3. preferring `Qwen3.5-35B-A3B` when available
4. ensuring the model is linked into `~/.local/share/ai-models`
5. selecting the local SOAIRO route
6. starting/restarting `llama-local.service` and `soairo.service`
7. waiting for readiness
8. showing `soairo status`
9. sending a small local query through the router
10. stopping services again unless told to keep them running

Example usage:

```bash
soairo models
python3 tests/smoke-local.py
python3 tests/smoke-local.py --keep-running
python3 tests/smoke-local.py --status-only
python3 tests/smoke-local.py --model Qwen3.5-35B-A3B
```

This is useful after installation, after changing local model configuration, or before publishing changes.

If you are testing local routes after a suspend/hibernate cycle, you can also use:

```bash
soairo wakeup
```

before running the smoke test.

---

## Uninstall

Remove installed files and services:

```bash
soairo uninstall
```

Optional flags may remove config or runtime state depending on implementation.

By default, config should be preserved unless explicitly purged.

---



---

## Retired Legacy Files

Older `ai-router`-named entrypoints and compatibility files are now retired.

If you are looking for previous wrappers or migration artifacts, see:

- `obsolete/`
- `obsolete/README.md`

Files moved there may be named like:

- `wrapper-ai-router.py`
- `wrapper-ai-router-test.py`
- `wrapper-install-ai-router`
- `wrapper-ai-router.service`
- `wrapper-config_template.py`

These are no longer the canonical interface and are kept only to document the migration.

---

## Suspend / Wakeup

SOAIRO includes two convenience commands for laptop workflows where you want to free local model RAM before suspend or hibernate:

### `soairo suspend`

This command:

- marks the current local runtime as suspended
- stops `llama-local.service`

Use it before suspending or hibernating your laptop if a local model is loaded and you want to free memory cleanly.

### `soairo wakeup`

This command:

- checks the currently selected route
- if the selected route is local and had been suspended, rewrites the local runtime files and restarts `llama-local.service`
- waits for the local route to become ready
- shows status afterwards

If the active route is remote, `soairo wakeup` will simply report that there is nothing local to resume.

### Typical workflow

```bash
soairo local
soairo suspend
# suspend / hibernate laptop
soairo wakeup
```

---

## Use Cases

SOAIRO works especially well for:

### Laptop + home lab
Use a remote self-hosted model when available, but keep a local route ready for on-device work.

### Travel / intermittent connectivity
Manually switch to a local route before going offline, then switch back to remote later.

### Single-user unified endpoint
Keep all tools pointed at one local endpoint while changing the actual backend with a single command.

### Editor + shell integration
Let Zed, shell env, and starship reflect the currently selected route automatically.

---

## Known Limitations

- Current design is focused on **single-user** setups.
- Local model switching depends on correct GGUF discovery or explicit `local_model_file`.
- Remote routes are manually selected; automatic online/offline switching is no longer the primary workflow.
- Zed integration is best-effort and depends on supported settings layouts.
- Notification delivery depends on a working desktop notification stack.
- The current implementation assumes `llama-server` is available at `/usr/bin/llama-server`.

---

## Security Notes

- Keep real API keys out of the repository.
- Prefer `env:VAR_NAME` for remote API keys.
- Treat `~/.config/soairo/config.toml` as sensitive if it contains secrets.
- Recommended permissions for config files: user-readable only.
- Do not commit local runtime state from `~/.local/share/soairo/`.

---

## Contributing

See:

- `CONTRIBUTING.md`

This project currently prioritizes:

- small, understandable code
- single-user Linux workflows
- minimal dependencies
- practical self-hosted routing

---

## License

MIT License. See:

- `LICENSE`
