"""Local-only development storage. Use synthetic records only."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone


class CaseStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS cases (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1))
                );
            """)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    def create(self, name: str) -> str:
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
            raise ValueError("Invalid case name")
        if any(ord(c) < 32 for c in name):
            raise ValueError("Invalid case name")
        case_id = uuid4().hex
        with self.connection() as db:
            db.execute("INSERT INTO cases(id,name,created_at) VALUES(?,?,?)",
                       (case_id, name.strip(), datetime.now(timezone.utc).isoformat()))
        return case_id

    def get(self, case_id: str):
        with self.connection() as db:
            row = db.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
            if row is None:
                raise KeyError("Unknown case")
            return dict(row)

    def list(self, include_archived: bool = False):
        with self.connection() as db:
            rows = db.execute(
                "SELECT * FROM cases WHERE archived=0 OR ?=1 ORDER BY created_at,id",
                (int(include_archived),))
            return [dict(row) for row in rows]

    def archive(self, case_id: str):
        with self.connection() as db:
            result = db.execute("UPDATE cases SET archived=1 WHERE id=?", (case_id,))
            if result.rowcount != 1:
                raise KeyError("Unknown case")
