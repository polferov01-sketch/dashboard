from pathlib import Path

import pytest

from objectdb import AttributeService, Database, ObjectService


@pytest.fixture
def database(tmp_path: Path) -> Database:
    db = Database(tmp_path / "test.sqlite3")
    db.initialize()
    return db


@pytest.fixture
def object_service(database: Database) -> ObjectService:
    return ObjectService(database)


@pytest.fixture
def attribute_service(database: Database) -> AttributeService:
    return AttributeService(database)
