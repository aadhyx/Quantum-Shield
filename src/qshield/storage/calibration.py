"""Read normalized calibration JSONL records without losing schema provenance."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from qshield.contracts.models import CalibrationSnapshot


def load_calibration_jsonl(path: str | Path) -> tuple[CalibrationSnapshot, ...]:
    records = []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if line.strip():
                try:
                    records.append(CalibrationSnapshot.model_validate_json(line))
                except Exception as exc:
                    raise ValueError(f"invalid calibration record at {path}:{line_number}: {exc}") from exc
    return tuple(records)


def write_calibration_jsonl(records: Iterable[CalibrationSnapshot], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(record.model_dump_json() + "\n")
