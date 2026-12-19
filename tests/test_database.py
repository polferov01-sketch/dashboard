import sqlite3

from objectdb import Database


def test_initialize_creates_expected_tables_and_trigger(database: Database) -> None:
    with database.transaction() as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        triggers = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'trigger'"
            )
        }
    assert {"objects", "object_attributes"}.issubset(tables)
    assert "trg_objects_prevent_cycle" in triggers
    assert database.check_integrity() == []


def test_foreign_keys_are_enabled_for_every_connection(database: Database) -> None:
    with database.transaction() as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_database_rejects_plain_memory_path() -> None:
    try:
        Database(":memory:")
    except ValueError as error:
        assert "file-backed" in str(error)
    else:
        raise AssertionError("Expected ValueError")


def test_database_constraints_reject_blank_attribute_values(database: Database) -> None:
    with database.transaction() as connection:
        object_id = connection.execute(
            "INSERT INTO objects DEFAULT VALUES"
        ).lastrowid
        try:
            connection.execute(
                "INSERT INTO object_attributes (object_id, name, value) VALUES (?, ?, ?)",
                (object_id, "   ", "value"),
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Expected database CHECK constraint to reject blank name")


def test_cycle_trigger_rejects_direct_sql_update(database: Database) -> None:
    with database.transaction() as connection:
        root_id = connection.execute(
            "INSERT INTO objects (name) VALUES (?)", ("Root",)
        ).lastrowid
        child_id = connection.execute(
            "INSERT INTO objects (parent_id, name) VALUES (?, ?)",
            (root_id, "Child"),
        ).lastrowid

        try:
            connection.execute(
                "UPDATE objects SET parent_id = ? WHERE id = ?",
                (child_id, root_id),
            )
        except sqlite3.IntegrityError as error:
            assert "Circular object hierarchy" in str(error)
        else:
            raise AssertionError("Expected trigger to reject a circular hierarchy")


def test_initialize_is_idempotent(database: Database) -> None:
    database.initialize()
    database.initialize()
    assert database.check_integrity() == []
