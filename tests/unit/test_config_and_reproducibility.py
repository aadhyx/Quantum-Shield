import random

import numpy as np
import pytest

from qshield.config import ConfigurationError, load_yaml_config
from qshield.reproducibility import build_run_manifest, seed_everything


def test_all_six_required_config_files_are_valid_mappings():
    from pathlib import Path
    config_dir = Path(__file__).parents[2] / "configs"
    for name in ("experiment", "backend", "labels", "noise", "models", "policy"):
        data = load_yaml_config(config_dir / f"{name}.yaml")
        assert "config_version" in data


def test_yaml_root_must_be_mapping(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("- item\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_yaml_config(path)


def test_seed_everything_is_repeatable():
    seed_everything(1234)
    first = (random.random(), float(np.random.random()))
    seed_everything(1234)
    second = (random.random(), float(np.random.random()))
    assert first == second


def test_seed_rejects_negative_and_boolean_values():
    with pytest.raises(ValueError):
        seed_everything(-1)
    with pytest.raises(ValueError):
        seed_everything(True)


def test_run_manifest_records_config_hash_and_missing_optional_packages(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text("x: 1\n", encoding="utf-8")
    manifest = build_run_manifest(seed=7, config_path=config, packages=("package-that-does-not-exist-qshield",))
    assert len(manifest.config_sha256) == 64
    assert manifest.package_versions[0][1] == "NOT_INSTALLED"
