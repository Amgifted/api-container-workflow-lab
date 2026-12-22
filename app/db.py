"""SQLite persistence layer (standard library only).

A deliberately small repository: one table, parameterised queries, and a
fresh connection per operation so the module is safe to use from FastAPI's
thread pool without shared-connection bookkeeping.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DATABASE_PATH = "data/tasks.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS qa_tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    dataset_name TEXT NOT NULL,
    check_type   TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending',
    priority     TEXT NOT NULL DEFAULT 'medium',
    assignee     TEXT,
    notes        TEXT,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_qa_tasks_status ON qa_tasks (status);
CREATE INDEX IF NOT EXISTS idx_qa_tasks_dataset ON qa_tasks (dataset_name);
"""

COLUMNS = (
    "id", "title", "dataset_name", "check_type", "status", "priority",
    "assignee", "notes", "created_at", "updated_at",
)
UPDATABLE = ("title", "dataset_name", "check_type", "status", "priority",
             "assignee", "notes")


def resolve_database_path(explicit: str | None = None) -> str:
    """Explicit argument wins, then $DATABASE_PATH, then the default."""
    return explicit or os.environ.get("DATABASE_PATH") or DEFAULT_DATABASE_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskRepository:
    def __init__(self, database_path: str | None = None) -> None:
        self.database_path = resolve_database_path(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialise(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @staticmethod
    def _to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row is not None else None

    def create(self, fields: dict[str, Any]) -> dict[str, Any]:
        now = utc_now()
        values = {**fields, "created_at": now, "updated_at": now}
        cols = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self._connect() as conn:
            cursor = conn.execute(
                f"INSERT INTO qa_tasks ({cols}) VALUES ({placeholders})",
                tuple(values.values()),
            )
            task_id = cursor.lastrowid
        task = self.get(task_id)
        assert task is not None  # just inserted
        return task

    def get(self, task_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {', '.join(COLUMNS)} FROM qa_tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        return self._to_dict(row)

    def list(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        dataset_name: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        clauses: list[str] = []
        params: list[Any] = []
        for column, value in (
            ("status", status), ("priority", priority),
            ("dataset_name", dataset_name),
        ):
            if value is not None:
                clauses.append(f"{column} = ?")
                params.append(value)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM qa_tasks {where}", params
            ).fetchone()[0]
            rows = conn.execute(
                f"SELECT {', '.join(COLUMNS)} FROM qa_tasks {where} "
                "ORDER BY id ASC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
        return [dict(r) for r in rows], total

    def update(self, task_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
        changes = {k: v for k, v in fields.items() if k in UPDATABLE}
        if self.get(task_id) is None:
            return None
        if changes:
            assignments = ", ".join(f"{k} = ?" for k in changes)
            with self._connect() as conn:
                conn.execute(
                    f"UPDATE qa_tasks SET {assignments}, updated_at = ? WHERE id = ?",
                    [*changes.values(), utc_now(), task_id],
                )
        return self.get(task_id)

    def delete(self, task_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM qa_tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0
