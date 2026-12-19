"""Public API for the hierarchical object database."""

from .database import Database
from .exceptions import (
    DuplicateAttributeNameError,
    InvalidHierarchyError,
    ObjectDatabaseError,
    RecordNotFoundError,
    ValidationError,
)
from .models import AttributeRecord, ObjectRecord
from .services import AttributeService, ObjectService

__all__ = [
    "AttributeRecord",
    "AttributeService",
    "Database",
    "DuplicateAttributeNameError",
    "InvalidHierarchyError",
    "ObjectDatabaseError",
    "ObjectRecord",
    "ObjectService",
    "RecordNotFoundError",
    "ValidationError",
]
