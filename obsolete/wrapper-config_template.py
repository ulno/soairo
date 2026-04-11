# Retired compatibility file.
#
# SOAIRO now uses a TOML configuration file at:
#   ~/.config/soairo/config.toml
#
# This legacy file is kept only to make the migration explicit.
# It is no longer used by the current SOAIRO implementation.
#
# Please use the canonical `soairo` command and the TOML config format instead.
#
# Example:
#   soairo install
#   soairo status
#   soairo list
#
# If you need a starting point for configuration, run:
#   soairo install
#
# That will create:
#   ~/.config/soairo/config.toml
#
# This file intentionally contains no executable configuration.

RETIRED = True
MESSAGE = "Use ~/.config/soairo/config.toml instead of config_template.py"
