"""Reproducibility helpers; no provider or network access is performed."""

from __future__ import annotations

import hashlib
import importlib.metadata
import platform
import random
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


@dataclass(frozen=True, slots=True)
class RunManifest:
    created_at_utc: str
    seed: int
    python_version: str
    platform: str
    config_sha256: str
    package_versions: tuple[tuple[str, str], ...]


def seed_everything(seed: int) -> None:
    """Seed Python and NumPy PRNGs. Pass explicit seeds to Qiskit/Aer separately."""
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    random.seed(seed)
    np.random.seed(seed)


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 digest of the exact file bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_run_manifest(
    *, seed: int, config_path: str | Path, packages: tuple[str, ...] = (
        "qshield", "numpy", "scipy", "pandas", "scikit-learn", "pydantic",
        "PyYAML", "qiskit", "qiskit-aer", "qiskit-ibm-runtime",
    ),
) -> RunManifest:
    """Capture environment and config provenance without reading credentials."""
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    versions: list[tuple[str, str]] = []
    for package in packages:
        try:
            version = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            version = "NOT_INSTALLED"
        versions.append((package, version))
    return RunManifest(
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        seed=seed,
        python_version=sys.version,
        platform=platform.platform(),
        config_sha256=sha256_file(config_path),
        package_versions=tuple(versions),
    )
