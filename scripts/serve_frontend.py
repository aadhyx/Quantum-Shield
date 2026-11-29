#!/usr/bin/env python3
"""Build-independent launcher for the integrated local Q-SHIELD frontend."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from qshield.api.server import serve  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the integrated Q-SHIELD frontend and local API.")
    parser.add_argument("--port", type=int, default=4173, help="HTTP port (default: 4173).")
    args = parser.parse_args()
    serve(
        static_dir=ROOT / "frontend" / "dist",
        sample_path=ROOT / "examples" / "qshield_analytic_toy_seed20261129_evidence.json",
        host="127.0.0.1",
        port=args.port,
    )


if __name__ == "__main__":
    main()
