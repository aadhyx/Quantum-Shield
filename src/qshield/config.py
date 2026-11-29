"""Safe YAML configuration loading with explicit top-level mapping validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class ConfigurationError(ValueError):
    """Raised when a Q-SHIELD YAML configuration is invalid."""


def load_yaml_config(path: str | Path) -> dict[str, Any]:
    """Load one YAML file as a mapping; reject empty files and non-mapping roots."""
    config_path = Path(path)
    try:
        with config_path.open("r", encoding="utf-8") as stream:
            data = yaml.safe_load(stream)
    except OSError as exc:
        raise ConfigurationError(f"cannot read configuration {config_path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"invalid YAML in {config_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigurationError(f"configuration root must be a mapping: {config_path}")
    return data
