# Obsolete / Legacy Compatibility Files

This directory contains files kept for **migration and compatibility** while the project transitions from the older `ai-router` layout to the unified **SOAIRO** layout.

## Canonical interface

The project should now be treated as:

- command: `soairo`
- optional alias: `airo`
- service: `soairo.service`
- config: `~/.config/soairo/config.toml`
- runtime state: `~/.local/share/soairo/`

## Why this directory exists

Earlier versions of the project used names such as:

- `ai-router.py`
- `ai-router-test.py`
- `install-ai-router`
- `ai-router.service`
- Python-based config templates under the old naming scheme

Those names may still be referenced by:

- old shell history
- local scripts
- systemd units
- notes or documentation
- existing user habits

To avoid breaking those workflows immediately, compatibility wrappers may still exist at the repository root or in installed locations. The copies in this directory are preserved as legacy references.

## What is considered obsolete

Files in this directory are **not** the canonical implementation anymore. They are here to:

- document the migration
- preserve older wrappers or compatibility shims
- make it easier to compare old and new behavior during cleanup

Legacy wrapper files moved here are now typically named with a `wrapper-` prefix, for example:

- `wrapper-ai-router.py`
- `wrapper-ai-router-test.py`
- `wrapper-install-ai-router`
- `wrapper-ai-router.service`
- `wrapper-config_template.py`

This makes it clearer that they are retained only as migration artifacts and are no longer the canonical entrypoints.

## Migration guidance

Prefer these commands going forward:

```bash
soairo
soairo status
soairo list
soairo install
soairo uninstall
soairo local
soairo remote
soairo 0
soairo 1
```

Instead of older commands such as:

```bash
./install-ai-router
./ai-router-test.py
python3 ai-router.py
```

## Notes

- Legacy files may be removed in a future release once migration is complete.
- If both old and new entrypoints exist, prefer the new `soairo` interface.
- If you are debugging behavior, always verify whether you are using a compatibility wrapper or the canonical `soairo` command.

## Related files

See also:

- `README.md`
- `CONTRIBUTING.md`
- `TODO.md`
- `VERSION`
- `soairo`
