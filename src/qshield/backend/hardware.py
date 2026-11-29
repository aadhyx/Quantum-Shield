"""Explicitly authorized hardware execution boundary (Phase 11).

The default budget is process-local for compatibility and tests. Production callers should
provide a SQLite ``ledger_path`` so reservations survive restarts and coordinate independent
processes. The ledger counts attempted submissions conservatively; uncertain outcomes must be
reconciled before a new authorization is issued.

This module never discovers accounts, reads secrets, submits jobs or collects hardware data on
import. Callers must supply an already-authenticated backend and an explicit signed-off budget.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol
import hashlib
import json
import sqlite3
from contextlib import closing
import threading

from pydantic import BaseModel, ConfigDict, Field


class HardwareAuthorization(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    authorization_id: str = Field(min_length=1)
    approved: bool
    approved_by: str = Field(min_length=1)
    backend_name: str = Field(min_length=1)
    maximum_jobs: int = Field(gt=0)
    maximum_total_shots: int = Field(gt=0)
    expires_at: datetime
    budget_reference: str = Field(min_length=1)

    def __init__(self, **data):
        super().__init__(**data)
        if self.expires_at.tzinfo is None or self.expires_at.utcoffset() is None:
            raise ValueError("authorization expiry must be timezone-aware")


class HardwareBackend(Protocol):
    name: str
    def run(self, circuit: Any, *, shots: int): ...


class HardwareBudget:
    """Atomic hardware job/shot reservation, optionally persisted in SQLite.

    ``ledger_path=None`` preserves the original in-memory contract. A file-backed ledger
    makes counters durable across process restarts and coordinates concurrent processes
    through SQLite's ``BEGIN IMMEDIATE`` transaction. Reservations are intentionally not
    refunded automatically: a provider timeout can occur after accepting a submitted job.
    Use a new authorization ID only after the team has reconciled the old authorization and
    approved a replacement budget.
    """

    def __init__(self, authorization: HardwareAuthorization, *,
                 ledger_path: str | Path | None = None):
        self.authorization = authorization
        self.ledger_path = Path(ledger_path).expanduser().resolve() if ledger_path is not None else None
        self._jobs_used = 0
        self._shots_used = 0
        self._lock = threading.Lock()
        self._fingerprint = hashlib.sha256(
            json.dumps(authorization.model_dump(mode="json"), sort_keys=True,
                       separators=(",", ":"), allow_nan=False).encode("utf-8")
        ).hexdigest()
        if self.ledger_path is not None:
            if str(ledger_path) == ":memory:":
                raise ValueError("use ledger_path=None for in-memory budgets; SQLite :memory: is not persistent")
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            self._initialize_ledger()

    def _connect(self) -> sqlite3.Connection:
        if self.ledger_path is None:
            raise RuntimeError("persistent ledger is not configured")
        connection = sqlite3.connect(self.ledger_path, timeout=30, isolation_level=None)
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize_ledger(self) -> None:
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS hardware_authorizations (
                    authorization_id TEXT PRIMARY KEY,
                    authorization_fingerprint TEXT NOT NULL,
                    backend_name TEXT NOT NULL,
                    maximum_jobs INTEGER NOT NULL,
                    maximum_total_shots INTEGER NOT NULL,
                    expires_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS hardware_reservations (
                    reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    authorization_id TEXT NOT NULL,
                    backend_name TEXT NOT NULL,
                    shots INTEGER NOT NULL CHECK (shots > 0),
                    reserved_at TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'RESERVED',
                    FOREIGN KEY (authorization_id)
                        REFERENCES hardware_authorizations(authorization_id)
                )
            """)
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT authorization_fingerprint FROM hardware_authorizations "
                "WHERE authorization_id = ?", (self.authorization.authorization_id,)
            ).fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO hardware_authorizations VALUES (?, ?, ?, ?, ?, ?)",
                    (self.authorization.authorization_id, self._fingerprint,
                     self.authorization.backend_name, self.authorization.maximum_jobs,
                     self.authorization.maximum_total_shots,
                     self.authorization.expires_at.astimezone(timezone.utc).isoformat()),
                )
            elif row[0] != self._fingerprint:
                connection.rollback()
                raise PermissionError(
                    "authorization_id already exists in the ledger with different approval terms"
                )
            connection.commit()

    def _persistent_usage(self) -> tuple[int, int]:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT COUNT(*), COALESCE(SUM(shots), 0) FROM hardware_reservations "
                "WHERE authorization_id = ?",
                (self.authorization.authorization_id,),
            ).fetchone()
        return int(row[0]), int(row[1])

    @property
    def jobs_used(self) -> int:
        if self.ledger_path is not None:
            return self._persistent_usage()[0]
        return self._jobs_used

    @property
    def shots_used(self) -> int:
        if self.ledger_path is not None:
            return self._persistent_usage()[1]
        return self._shots_used

    def authorize_submission(self, *, backend_name: str, shots: int,
                             now: datetime | None = None) -> None:
        t = now or datetime.now(timezone.utc)
        if t.tzinfo is None or t.utcoffset() is None:
            raise ValueError("submission time must be timezone-aware")
        auth = self.authorization
        if not auth.approved:
            raise PermissionError("hardware execution requires explicit approval")
        if auth.expires_at <= t:
            raise PermissionError("hardware authorization has expired")
        if backend_name != auth.backend_name:
            raise PermissionError("backend does not match the approved authorization")
        if shots < 1:
            raise ValueError("shots must be positive")

        if self.ledger_path is None:
            with self._lock:
                if self._jobs_used + 1 > auth.maximum_jobs:
                    raise PermissionError("approved job budget would be exceeded")
                if self._shots_used + shots > auth.maximum_total_shots:
                    raise PermissionError("approved shot budget would be exceeded")
                self._jobs_used += 1
                self._shots_used += shots
            return

        # BEGIN IMMEDIATE serializes reservations across independent processes.
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            stored = connection.execute(
                "SELECT authorization_fingerprint FROM hardware_authorizations "
                "WHERE authorization_id = ?", (auth.authorization_id,)
            ).fetchone()
            if stored is None or stored[0] != self._fingerprint:
                connection.rollback()
                raise PermissionError("persistent authorization ledger does not match this approval")
            jobs_used, shots_used = connection.execute(
                "SELECT COUNT(*), COALESCE(SUM(shots), 0) FROM hardware_reservations "
                "WHERE authorization_id = ?", (auth.authorization_id,)
            ).fetchone()
            if int(jobs_used) + 1 > auth.maximum_jobs:
                connection.rollback()
                raise PermissionError("approved job budget would be exceeded")
            if int(shots_used) + shots > auth.maximum_total_shots:
                connection.rollback()
                raise PermissionError("approved shot budget would be exceeded")
            connection.execute(
                "INSERT INTO hardware_reservations "
                "(authorization_id, backend_name, shots, reserved_at, state) "
                "VALUES (?, ?, ?, ?, 'RESERVED')",
                (auth.authorization_id, backend_name, shots, t.astimezone(timezone.utc).isoformat()),
            )
            connection.commit()


def submit_authorized(backend: HardwareBackend, circuit: Any, *, shots: int,
                      budget: HardwareBudget, now: datetime | None = None):
    """Submit one explicitly authorized job to a caller-supplied backend.

    Production callers should use ``HardwareBudget(..., ledger_path=...)`` so job/shot
    reservations persist across restarts and concurrent processes. A reservation occurs
    before the provider call; uncertain submissions remain charged until reconciled.
    """
    budget.authorize_submission(backend_name=str(backend.name), shots=shots, now=now)
    return backend.run(circuit, shots=shots)
