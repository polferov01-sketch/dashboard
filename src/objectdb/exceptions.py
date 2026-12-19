"""Domain exceptions raised by the object database package."""


class ObjectDatabaseError(Exception):
    """Base exception for errors raised by this package."""


class RecordNotFoundError(ObjectDatabaseError):
    """Raised when an object or attribute does not exist."""


class ValidationError(ObjectDatabaseError, ValueError):
    """Raised when input data violates a domain rule."""


class InvalidHierarchyError(ValidationError):
    """Raised when an operation would create an invalid hierarchy."""


class DuplicateAttributeNameError(ValidationError):
    """Raised when an object already has an attribute with the same name."""
