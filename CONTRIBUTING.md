# Contributing to SOAIRO (Sovereign AI Router)

Thanks for your interest in contributing.

This project is intentionally lightweight and currently optimized for a **single-user laptop workflow** (online/offline routing between remote self-hosted inference and local `llama.cpp`). Contributions that keep this simplicity are especially welcome.

---

## Project Goals

- Reliable online/offline switching based on remote health checks.
- Minimal dependencies and easy installation on Linux (Arch/CachyOS focus).
- Practical integrations for day-to-day local workflows (systemd, shell env, Zed, Starship).

---

## Ways to Contribute

- Bug reports (especially with logs and reproducible steps)
- Fixes for flapping/edge-case routing behavior
- Documentation improvements
- Small UX improvements for installer/tester scripts
- Compatibility fixes for Linux desktop/systemd environments

---

## Before You Start

1. Open an issue (or discussion) for larger changes.
2. Keep changes focused and small when possible.
3. Prefer backward-compatible changes to config and scripts.
4. Preserve the single-user-first design unless explicitly discussed.

---

## Development Setup

From the repository root:

```bash
chmod +x ./install-ai-router
./install-ai-router install --dry-run
./install-ai-router install
```

Check service status/logs:

```bash
systemctl --user status ai-router.service
journalctl --user -u ai-router.service -f
```

Run tester:

```bash
./ai-router-test.py
./ai-router-test.py --status
./ai-router-test.py --models
./ai-router-test.py --chat "hello"
```

---

## Coding Guidelines

- Keep dependencies minimal (standard library preferred where practical).
- Keep config-driven behavior in `~/.config/ai-router/config.py`.
- Avoid hardcoding personal/private endpoints and API keys.
- Prefer clear logs for operational behavior (mode switches, health-check outcomes).
- Keep installer behavior explicit and safe (support dry-run and clear output).

---

## Configuration & Compatibility Expectations

When modifying behavior, keep these stable unless there is strong reason:

- Config path: `~/.config/ai-router/config.py`
- Runtime sync files: `~/.local/ai-router/`
- User service scope (`systemctl --user`)
- OpenAI-compatible local endpoint behavior

If a change affects any of the above, update README and mention migration impact in PR notes.

---

## Testing Expectations

At minimum, verify manually:

1. Install/update path works:
   - `./install-ai-router install`
   - `./install-ai-router install --dry-run`
2. Router service restarts and runs.
3. Online/offline switch behavior updates:
   - shell env file
   - status icon
   - Zed model token fields (if configured)
4. Tester output remains readable and accurate.

If you add or change logic-heavy code, include a small test or validation script where reasonable.

---

## Pull Request Checklist

Before submitting:

- [ ] Code is focused and documented.
- [ ] README updated (if behavior/config/flags changed).
- [ ] No personal keys/URLs leaked in committed files.
- [ ] Installer/help output updated if new flags were added.
- [ ] Manual verification steps included in PR description.
- [ ] Logs/errors are understandable for users.

---

## Reporting Bugs

Please include:

- OS/distribution and shell
- relevant config values (redact secrets)
- command used
- expected behavior vs actual behavior
- relevant logs from:

```bash
journalctl --user -u ai-router.service -n 200 --no-pager
```

---

## Security Notes

- Never commit real API keys.
- Use placeholder values in templates and examples.
- Prefer redacting sensitive data in screenshots/logs/bug reports.

---

## License

By contributing, you agree that your contributions are licensed under the project’s MIT License.