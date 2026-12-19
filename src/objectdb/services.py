"""Application services with validated operations over the database."""

from __future__ import annotations

import sqlite3
from typing import Final

from .database import Database
from .exceptions import (
    DuplicateAttributeNameError,
    InvalidHierarchyError,
    RecordNotFoundError,
    ValidationError,
)
from .models import AttributeRecord, ObjectRecord
from .repositories import AttributeRepository, ObjectRepository


class _Unset:
    pass


UNSET: Final = _Unset()


def _validate_optional_text(field: str, value: str | None) -> None:
    if value is not None and not isinstance(value, str):
        raise ValidationError(f"{field} must be a string or None")


def _validate_attribute_text(name: str, value: str) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("Attribute name must not be empty")
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("Attribute value must not be empty")


def _raise_attribute_integrity_error(error: sqlite3.IntegrityError) -> None:
    message = str(error)
    if "object_attributes.object_id, object_attributes.name" in message:
        raise DuplicateAttributeNameError(
            "An attribute with this name already exists for the object"
        ) from error
    if "FOREIGN KEY constraint failed" in message:
        raise RecordNotFoundError("The referenced object does not exist") from error
    if "CHECK constraint failed" in message:
        raise ValidationError("Attribute name and value must not be empty") from error
    raise error


class ObjectService:
    """Business operations for hierarchical objects."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def create_object(
        self,
        *,
        name: str | None = None,
        designation: str | None = None,
        organization: str | None = None,
        parent_id: int | None = None,
    ) -> ObjectRecord:
        _validate_optional_text("name", name)
        _validate_optional_text("designation", designation)
        _validate_optional_text("organization", organization)
        with self._database.transaction() as connection:
            repository = ObjectRepository(connection)
            if parent_id is not None and not repository.exists(parent_id):
                raise RecordNotFoundError(f"Parent object {parent_id} does not exist")
            object_id = repository.create(
                parent_id=parent_id,
                name=name,
                designation=designation,
                organization=organization,
            )
            record = repository.get(object_id)
            assert record is not None
            return record

    def get_object(self, object_id: int) -> ObjectRecord | None:
        with self._database.transaction() as connection:
            return ObjectRepository(connection).get(object_id)

    def list_roots(self) -> list[ObjectRecord]:
        with self._database.transaction() as connection:
            return ObjectRepository(connection).list_roots()

    def list_children(self, parent_id: int) -> list[ObjectRecord]:
        with self._database.transaction() as connection:
            repository = ObjectRepository(connection)
            if not repository.exists(parent_id):
                raise RecordNotFoundError(f"Object {parent_id} does not exist")
            return repository.list_children(parent_id)

    def list_all(self) -> list[ObjectRecord]:
        with self._database.transaction() as connection:
            return ObjectRepository(connection).list_all()

    def get_descendants(self, object_id: int) -> list[ObjectRecord]:
        with self._database.transaction() as connection:
            repository = ObjectRepository(connection)
            if not repository.exists(object_id):
                raise RecordNotFoundError(f"Object {object_id} does not exist")
            descendant_ids = repository.get_descendant_ids(object_id)
            return [
                item for item in repository.list_all() if item.id in descendant_ids
            ]

    def update_object(
        self,
        object_id: int,
        *,
        name: str | None | _Unset = UNSET,
        designation: str | None | _Unset = UNSET,
        organization: str | None | _Unset = UNSET,
    ) -> ObjectRecord:
        fields: dict[str, str | None] = {}
        for field, value in (
            ("name", name),
            ("designation", designation),
            ("organization", organization),
        ):
            if value is not UNSET:
                _validate_optional_text(field, value)  # type: ignore[arg-type]
                fields[field] = value  # type: ignore[assignment]
        if not fields:
            raise ValidationError("At least one field must be provided")

        with self._database.transaction() as connection:
            repository = ObjectRepository(connection)
            if not repository.exists(object_id):
                raise RecordNotFoundError(f"Object {object_id} does not exist")
            repository.update_fields(object_id, fields)
            record = repository.get(object_id)
            assert record is not None
            return record

    def move_object(self, object_id: int, new_parent_id: int | None) -> ObjectRecord:
        with self._database.transaction() as connection:
            repository = ObjectRepository(connection)
            if not repository.exists(object_id):
                raise RecordNotFoundError(f"Object {object_id} does not exist")
            if new_parent_id is not None:
                if not repository.exists(new_parent_id):
                    raise RecordNotFoundError(
                        f"Parent object {new_parent_id} does not exist"
                    )
                if new_parent_id == object_id:
                    raise InvalidHierarchyError("An object cannot be its own parent")
                if new_parent_id in repository.get_descendant_ids(object_id):
                    raise InvalidHierarchyError(
                        "An object cannot be moved into its own descendant"
                    )
            try:
                repository.move(object_id, new_parent_id)
            except sqlite3.IntegrityError as error:
                raise InvalidHierarchyError(str(error)) from error
            record = repository.get(object_id)
            assert record is not None
            return record

    def delete_object(self, object_id: int) -> None:
        with self._database.transaction() as connection:
            repository = ObjectRepository(connection)
            if not repository.exists(object_id):
                raise RecordNotFoundError(f"Object {object_id} does not exist")
            # ON DELETE SET NULL promotes direct children to roots; their own
            # descendants remain attached. Attribute rows are cascaded away.
            repository.delete(object_id)


class AttributeService:
    """Business operations for object-bound attributes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def create_attribute(
        self, object_id: int, name: str, value: str
    ) -> AttributeRecord:
        _validate_attribute_text(name, value)
        with self._database.transaction() as connection:
            objects = ObjectRepository(connection)
            if not objects.exists(object_id):
                raise RecordNotFoundError(f"Object {object_id} does not exist")
            repository = AttributeRepository(connection)
            try:
                attribute_id = repository.create(object_id, name, value)
            except sqlite3.IntegrityError as error:
                _raise_attribute_integrity_error(error)
            record = repository.get(attribute_id)
            assert record is not None
            return record

    def get_attribute(self, attribute_id: int) -> AttributeRecord | None:
        with self._database.transaction() as connection:
            return AttributeRepository(connection).get(attribute_id)

    def list_attributes(self, object_id: int) -> list[AttributeRecord]:
        with self._database.transaction() as connection:
            if not ObjectRepository(connection).exists(object_id):
                raise RecordNotFoundError(f"Object {object_id} does not exist")
            return AttributeRepository(connection).list_for_object(object_id)

    def update_attribute(
        self, attribute_id: int, *, name: str, value: str
    ) -> AttributeRecord:
        _validate_attribute_text(name, value)
        with self._database.transaction() as connection:
            repository = AttributeRepository(connection)
            if repository.get(attribute_id) is None:
                raise RecordNotFoundError(f"Attribute {attribute_id} does not exist")
            try:
                repository.update(attribute_id, name, value)
            except sqlite3.IntegrityError as error:
                _raise_attribute_integrity_error(error)
            record = repository.get(attribute_id)
            assert record is not None
            return record

    def delete_attribute(self, attribute_id: int) -> None:
        with self._database.transaction() as connection:
            repository = AttributeRepository(connection)
            if repository.get(attribute_id) is None:
                raise RecordNotFoundError(f"Attribute {attribute_id} does not exist")
            repository.delete(attribute_id)
