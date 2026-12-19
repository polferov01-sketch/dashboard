"""SQL repositories. Business rules belong in the service layer."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence

from .models import AttributeRecord, ObjectRecord


class ObjectRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    @staticmethod
    def _record(row: sqlite3.Row | None) -> ObjectRecord | None:
        if row is None:
            return None
        return ObjectRecord(
            id=row["id"],
            parent_id=row["parent_id"],
            name=row["name"],
            designation=row["designation"],
            organization=row["organization"],
        )

    def get(self, object_id: int) -> ObjectRecord | None:
        row = self._connection.execute(
            """SELECT id, parent_id, name, designation, organization
               FROM objects WHERE id = ?""",
            (object_id,),
        ).fetchone()
        return self._record(row)

    def exists(self, object_id: int) -> bool:
        return self._connection.execute(
            "SELECT 1 FROM objects WHERE id = ?", (object_id,)
        ).fetchone() is not None

    def create(
        self,
        *,
        parent_id: int | None,
        name: str | None,
        designation: str | None,
        organization: str | None,
    ) -> int:
        cursor = self._connection.execute(
            """INSERT INTO objects (parent_id, name, designation, organization)
               VALUES (?, ?, ?, ?)""",
            (parent_id, name, designation, organization),
        )
        return int(cursor.lastrowid)

    def update_fields(self, object_id: int, fields: dict[str, str | None]) -> None:
        allowed = {"name", "designation", "organization"}
        if not fields or not fields.keys() <= allowed:
            raise ValueError("No valid object fields supplied")
        assignments = ", ".join(f"{field} = ?" for field in fields)
        values: Sequence[object] = (*fields.values(), object_id)
        self._connection.execute(
            f"UPDATE objects SET {assignments} WHERE id = ?", values
        )

    def move(self, object_id: int, parent_id: int | None) -> None:
        self._connection.execute(
            "UPDATE objects SET parent_id = ? WHERE id = ?",
            (parent_id, object_id),
        )

    def delete(self, object_id: int) -> None:
        self._connection.execute("DELETE FROM objects WHERE id = ?", (object_id,))

    def list_roots(self) -> list[ObjectRecord]:
        rows = self._connection.execute(
            """SELECT id, parent_id, name, designation, organization
               FROM objects WHERE parent_id IS NULL
               ORDER BY name COLLATE NOCASE, id"""
        ).fetchall()
        return [self._record(row) for row in rows if row is not None]

    def list_children(self, parent_id: int) -> list[ObjectRecord]:
        rows = self._connection.execute(
            """SELECT id, parent_id, name, designation, organization
               FROM objects WHERE parent_id = ?
               ORDER BY name COLLATE NOCASE, id""",
            (parent_id,),
        ).fetchall()
        return [self._record(row) for row in rows if row is not None]

    def list_all(self) -> list[ObjectRecord]:
        rows = self._connection.execute(
            """SELECT id, parent_id, name, designation, organization
               FROM objects ORDER BY id"""
        ).fetchall()
        return [self._record(row) for row in rows if row is not None]

    def get_descendant_ids(self, object_id: int) -> set[int]:
        rows = self._connection.execute(
            """WITH RECURSIVE descendants(id) AS (
                   SELECT id FROM objects WHERE parent_id = ?
                   UNION ALL
                   SELECT child.id
                   FROM objects AS child
                   INNER JOIN descendants AS parent ON child.parent_id = parent.id
               )
               SELECT id FROM descendants""",
            (object_id,),
        ).fetchall()
        return {int(row[0]) for row in rows}


class AttributeRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    @staticmethod
    def _record(row: sqlite3.Row | None) -> AttributeRecord | None:
        if row is None:
            return None
        return AttributeRecord(
            id=row["id"],
            object_id=row["object_id"],
            name=row["name"],
            value=row["value"],
        )

    def get(self, attribute_id: int) -> AttributeRecord | None:
        row = self._connection.execute(
            """SELECT id, object_id, name, value
               FROM object_attributes WHERE id = ?""",
            (attribute_id,),
        ).fetchone()
        return self._record(row)

    def create(self, object_id: int, name: str, value: str) -> int:
        cursor = self._connection.execute(
            """INSERT INTO object_attributes (object_id, name, value)
               VALUES (?, ?, ?)""",
            (object_id, name, value),
        )
        return int(cursor.lastrowid)

    def list_for_object(self, object_id: int) -> list[AttributeRecord]:
        rows = self._connection.execute(
            """SELECT id, object_id, name, value
               FROM object_attributes WHERE object_id = ?
               ORDER BY name COLLATE NOCASE, id""",
            (object_id,),
        ).fetchall()
        return [self._record(row) for row in rows if row is not None]

    def update(self, attribute_id: int, name: str, value: str) -> None:
        self._connection.execute(
            """UPDATE object_attributes SET name = ?, value = ? WHERE id = ?""",
            (name, value, attribute_id),
        )

    def delete(self, attribute_id: int) -> None:
        self._connection.execute(
            "DELETE FROM object_attributes WHERE id = ?", (attribute_id,)
        )
