"""Immutable data-transfer models returned by the service layer."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ObjectRecord:
    id: int
    parent_id: int | None
    name: str | None
    designation: str | None
    organization: str | None


@dataclass(frozen=True, slots=True)
class AttributeRecord:
    id: int
    object_id: int
    name: str
    value: str
