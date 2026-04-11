# TODO

Roadmap and future ideas for **SOAIRO**.

## High Priority

- [ ] Add **manual route override state inspection**:
  - show selected route
  - show active route
  - show active backend URL/model
  - show whether local `llama-local.service` is active
  - expose this in a compact machine-readable format

- [ ] Improve **local model selection UX**:
  - allow selecting a local route by exact GGUF filename
  - allow selecting a local route by fuzzy model match
  - show candidate matches before switching
  - detect ambiguous matches and fail clearly

- [ ] Add **route validation** command:
  - validate `~/.config/soairo/config.toml`
  - verify required fields per route
  - verify local model file existence for local routes
  - verify remote URL / health URL formatting for remote routes

## Reliability & Behavior

- [ ] Add configurable **router request timeout** for proxied upstream calls.
- [ ] Add configurable **service startup wait** for local llama readiness.
- [ ] Improve local startup diagnostics:
  - log selected local model file clearly
  - log alias passed to `llama-server`
  - log why local model resolution failed
- [ ] Add optional **cooldown window** after route switches to avoid repeated restarts.
- [ ] Add structured log lines for easier filtering in `journalctl`.

## Integrations

- [ ] Add explicit **integration status** in `soairo status`:
  - Zed file found / parse status / model match status
  - starship status icon file presence
  - shell env file freshness
  - abc config presence
- [ ] Improve Zed sync diagnostics:
  - log exact provider path matched in `settings.json`
  - show old vs new token values when updating
- [ ] Add optional dry-run mode for runtime integration updates.
- [ ] Add optional route-specific shell exports beyond:
  - `AI_CONTEXT_MODE`
  - `AI_MAX_TOKENS`
  - `OPENAI_BASE_URL`
  - `OPENAI_API_KEY`

## Testing

- [ ] Add unit tests for:
  - route parsing from TOML
  - route selection by index/name/tag
  - local model resolution
  - Zed model entry update logic
  - trailing-comma sanitization for Zed settings
  - chat response extraction logic
- [ ] Expand smoke tests:
  - remote route smoke test
  - route switching smoke test
  - Zed update verification
  - shell env/status icon verification
- [ ] Add a simple CI check to run syntax/tests on push.

## Documentation

- [ ] Add a dedicated **configuration reference** section for `config.toml`.
- [ ] Add a dedicated **route examples** section:
  - one local route
  - one remote route
  - multiple remote routes
  - explicit local model file example
- [ ] Add a **publishing/release checklist** document.
- [ ] Add a troubleshooting matrix:
  - symptom → likely cause → fix
- [ ] Document recommended file permissions for:
  - `~/.config/soairo/config.toml`
  - runtime files under `~/.local/share/soairo/`

## Packaging & Release

- [ ] Add a minimal `RELEASE.md`:
  - version bump
  - changelog notes
  - install/uninstall verification
  - docs sync
  - smoke test run
- [ ] Consider distro-friendly packaging notes (AUR / Arch helper guidance).
- [ ] Add a changelog file for future releases.

## Nice-to-Have

- [ ] Expose a tiny local status endpoint such as:
  - `/v1/router/status`
- [ ] Add route-specific prompt/test presets for smoke tests.
- [ ] Add optional desktop notification throttling.
- [ ] Add optional route grouping or labels for larger personal setups.
- [ ] Add a compact `soairo current` command that prints only the selected route and model.