"""SQLite connection management and database initialization."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path
from typing import Iterator


class Database:
    """Manage connections to a local SQLite database.

    A new connection is opened for each transaction. This avoids sharing a
    connection between unrelated operations and keeps transaction boundaries
    explicit. Use a file path; separate connections to plain :memory: databases
    would otherwise see different databases.
    """

    def __init__(self, path: str | Path, *, timeout: float = 5.0) -> None:
        raw_path = str(path)
        if raw_path == ":memory:":
            raise ValueError(
                "Use a file-backed SQLite database; ':memory:' is not supported "
                "by the per-transaction connection model."
            )
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        self.path = Path(path).expanduser().resolve()
        self.timeout = timeout

    def connect(self) -> sqlite3.Connection:
        """Open and configure a SQLite connection."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=self.timeout)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(f"PRAGMA busy_timeout = {int(self.timeout * 1000)}")
        return connection

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection and commit on success or roll back on failure."""
        connection = self.connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the database tables, indexes, and integrity triggers."""
        schema = files("objectdb").joinpath("schema.sql").read_text(encoding="utf-8")
        connection = self.connect()
        try:
            connection.executescript(schema)
        finally:
            connection.close()

    def check_integrity(self) -> list[str]:
        """Return SQLite integrity-check messages (an empty list means OK)."""
        with self.transaction() as connection:
            rows = connection.execute("PRAGMA integrity_check").fetchall()
        return [str(row[0]) for row in rows if row[0] != "ok"]
