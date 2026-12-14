"""Audit log: one row per run, one per step, and a done-items table for idempotency."""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

import psycopg


class Audit(Protocol):
    def start_run(self, flow: str) -> uuid.UUID: ...
    def step(self, run_id: uuid.UUID, name: str, status: str, *, item_key: str | None = None, attempt: int = 1,
             locator: str | None = None, detail: str | None = None, screenshot: str | None = None,
             duration_ms: int | None = None) -> None: ...
    def finish(self, run_id: uuid.UUID, status: str, stats: dict[str, Any]) -> None: ...
    def is_done(self, flow: str, item_key: str) -> bool: ...
    def mark_done(self, flow: str, item_key: str, run_id: uuid.UUID, result: dict[str, Any]) -> None: ...


class PgAudit:
    def __init__(self, dsn: str) -> None:
        self.conn = psycopg.connect(dsn, autocommit=True)

    def start_run(self, flow: str) -> uuid.UUID:
        run_id = uuid.uuid4()
        self.conn.execute("INSERT INTO runs (id, flow) VALUES (%s, %s)", (run_id, flow))
        return run_id

    def step(self, run_id, name, status, *, item_key=None, attempt=1, locator=None, detail=None, screenshot=None,
             duration_ms=None):
        self.conn.execute(
            "INSERT INTO steps (run_id, item_key, name, attempt, status, locator, detail, screenshot, duration_ms)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (run_id, item_key, name, attempt, status, locator, (detail or "")[:2000] or None, screenshot, duration_ms))

    def finish(self, run_id, status, stats):
        self.conn.execute("UPDATE runs SET finished_at = now(), status = %s, stats = %s WHERE id = %s",
                          (status, json.dumps(stats), run_id))

    def is_done(self, flow, item_key):
        return self.conn.execute("SELECT 1 FROM done_items WHERE flow = %s AND item_key = %s", (flow, item_key)).fetchone() is not None

    def mark_done(self, flow, item_key, run_id, result):
        # ON CONFLICT: a second run racing on the same item keeps the first result.
        self.conn.execute("INSERT INTO done_items (flow, item_key, run_id, result) VALUES (%s, %s, %s, %s)"
                          " ON CONFLICT (flow, item_key) DO NOTHING", (flow, item_key, run_id, json.dumps(result)))


@dataclass
class MemoryAudit:
    """Same contract in memory, for unit tests."""
    runs: dict[uuid.UUID, dict[str, Any]] = field(default_factory=dict)
    steps: list[dict[str, Any]] = field(default_factory=list)
    done: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)

    def start_run(self, flow):
        run_id = uuid.uuid4()
        self.runs[run_id] = {"flow": flow, "status": "running"}
        return run_id

    def step(self, run_id, name, status, **kw):
        self.steps.append({"run_id": run_id, "name": name, "status": status, **kw})

    def finish(self, run_id, status, stats):
        self.runs[run_id].update(status=status, stats=stats)

    def is_done(self, flow, item_key):
        return (flow, item_key) in self.done

    def mark_done(self, flow, item_key, run_id, result):
        self.done.setdefault((flow, item_key), result)
