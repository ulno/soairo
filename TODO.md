# TODO

Roadmap and future ideas for `ai-router`.

## High Priority

- [ ] Add **manual mode override** (single-user):
  - Force `online` mode (always prefer remote)
  - Force `offline` mode (always prefer local)
  - Return to `auto` mode (health-check driven)
  - Persist override in a small state file and surface it in logs/notifications
  - Ensure override also updates:
    - `~/.local/ai-router/env.sh`
    - `~/.local/ai-router/status_icon`
    - Zed token sync

- [ ] Add a lightweight **status command** output format (machine-readable):
  - Current mode (`online`/`offline`)
  - Last health check reason
  - Debounce counters
  - Active target URL/model

## Reliability & Behavior

- [ ] Add optional **health check jitter** to reduce synchronized polling bursts.
- [ ] Add configurable **health check interval** in config.
- [ ] Add optional **cooldown window** after mode switches to reduce flapping.
- [ ] Improve startup behavior:
  - Distinguish “initial detection” from real mode changes in all logs and notifications.
- [ ] Add structured log lines for easier filtering in `journalctl`.

## Integrations

- [ ] Add explicit “integration status” in tester output:
  - Zed file found / parse status / model match status
  - Starship status icon file presence
  - Shell env file freshness
- [ ] Improve Zed sync diagnostics:
  - Log exact provider path matched (`language_models.*`) when updating.
- [ ] Add optional dry-run mode for runtime integrations (no writes, print intended changes).

## Testing

- [ ] Add unit tests for:
  - Zed model entry update logic (all supported settings layouts)
  - Trailing-comma sanitization parser
  - Mode-to-token mapping
- [ ] Add integration-style smoke test:
  - Simulate online/offline transitions and verify:
    - env file values
    - icon values
    - Zed token updates
- [ ] Add a simple CI check to run syntax/tests on push.

## Documentation

- [ ] Add a dedicated “Use cases” section with real-world scenarios.
- [ ] Add a “Known limitations” section.
- [ ] Add a “Security notes” section:
  - API key handling in config
  - Recommended file permissions
- [ ] Add troubleshooting matrix:
  - symptom → likely cause → fix
- [ ] Keep README defaults in sync with `config_template.py` automatically (script/check).

## Packaging & Release

- [ ] Add a minimal release checklist document (`RELEASE.md`):
  - version bump
  - changelog notes
  - install/uninstall verification
  - docs sync
- [ ] Consider distro-friendly packaging metadata (AUR helper notes).

## Nice-to-Have

- [ ] Expose a tiny local status endpoint (e.g. `/v1/router/status`).
- [ ] Optional per-mode model override for tester/demo prompts.
- [ ] Optional desktop notification throttling (avoid repetitive alerts during unstable links).