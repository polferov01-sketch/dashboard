import pytest

from objectdb import (
    DuplicateAttributeNameError,
    InvalidHierarchyError,
    RecordNotFoundError,
    ValidationError,
)


def test_create_and_update_object(object_service) -> None:
    item = object_service.create_object(name="Pump", designation="P-101")
    updated = object_service.update_object(item.id, organization="Plant A")
    assert updated.name == "Pump"
    assert updated.designation == "P-101"
    assert updated.organization == "Plant A"

    cleared = object_service.update_object(item.id, designation=None)
    assert cleared.designation is None


def test_objects_support_unlimited_depth_and_listing(object_service) -> None:
    root = object_service.create_object(name="Root")
    child = object_service.create_object(name="Child", parent_id=root.id)
    grandchild = object_service.create_object(name="Grandchild", parent_id=child.id)
    great_grandchild = object_service.create_object(
        name="Great-grandchild", parent_id=grandchild.id
    )

    assert [item.id for item in object_service.list_roots()] == [root.id]
    assert [item.id for item in object_service.list_children(root.id)] == [child.id]
    assert {item.id for item in object_service.get_descendants(root.id)} == {
        child.id,
        grandchild.id,
        great_grandchild.id,
    }


def test_moving_object_preserves_its_subtree(object_service) -> None:
    first_root = object_service.create_object(name="First")
    second_root = object_service.create_object(name="Second")
    moving = object_service.create_object(name="Moving", parent_id=first_root.id)
    child = object_service.create_object(name="Child", parent_id=moving.id)
    grandchild = object_service.create_object(name="Grandchild", parent_id=child.id)

    moved = object_service.move_object(moving.id, second_root.id)
    assert moved.parent_id == second_root.id
    assert object_service.get_object(child.id).parent_id == moving.id
    assert object_service.get_object(grandchild.id).parent_id == child.id


def test_move_rejects_self_and_descendant_cycles(object_service) -> None:
    root = object_service.create_object(name="Root")
    child = object_service.create_object(name="Child", parent_id=root.id)
    grandchild = object_service.create_object(name="Grandchild", parent_id=child.id)

    with pytest.raises(InvalidHierarchyError):
        object_service.move_object(root.id, root.id)
    with pytest.raises(InvalidHierarchyError):
        object_service.move_object(root.id, grandchild.id)


def test_delete_parent_promotes_direct_children_and_preserves_subtrees(
    object_service, attribute_service
) -> None:
    root = object_service.create_object(name="Root")
    child_a = object_service.create_object(name="A", parent_id=root.id)
    child_b = object_service.create_object(name="B", parent_id=root.id)
    grandchild = object_service.create_object(name="A.1", parent_id=child_a.id)
    attribute_service.create_attribute(root.id, "Owner", "Operations")
    child_attribute = attribute_service.create_attribute(child_a.id, "Model", "X1")

    object_service.delete_object(root.id)

    assert object_service.get_object(root.id) is None
    assert {item.id for item in object_service.list_roots()} == {child_a.id, child_b.id}
    assert object_service.get_object(child_a.id).parent_id is None
    assert object_service.get_object(grandchild.id).parent_id == child_a.id
    assert attribute_service.get_attribute(child_attribute.id) is not None
    assert attribute_service.list_attributes(child_a.id)[0].value == "X1"


def test_delete_object_removes_only_its_attributes(object_service, attribute_service) -> None:
    first = object_service.create_object(name="First")
    second = object_service.create_object(name="Second")
    first_attribute = attribute_service.create_attribute(first.id, "Type", "A")
    second_attribute = attribute_service.create_attribute(second.id, "Type", "B")

    object_service.delete_object(first.id)

    assert attribute_service.get_attribute(first_attribute.id) is None
    assert attribute_service.get_attribute(second_attribute.id).value == "B"


def test_attribute_names_unique_per_object_only(object_service, attribute_service) -> None:
    first = object_service.create_object(name="First")
    second = object_service.create_object(name="Second")
    created = attribute_service.create_attribute(first.id, "Type", "Pump")
    other = attribute_service.create_attribute(second.id, "Type", "Valve")

    with pytest.raises(DuplicateAttributeNameError):
        attribute_service.create_attribute(first.id, "Type", "Compressor")

    assert created.object_id == first.id
    assert other.object_id == second.id


def test_attribute_validation_and_full_record_update(object_service, attribute_service) -> None:
    item = object_service.create_object(name="Unit")
    with pytest.raises(ValidationError):
        attribute_service.create_attribute(item.id, "   ", "value")
    with pytest.raises(ValidationError):
        attribute_service.create_attribute(item.id, "Name", "\t  ")

    record = attribute_service.create_attribute(item.id, "Type", "Pump")
    updated = attribute_service.update_attribute(
        record.id, name="Category", value="Equipment"
    )
    assert (updated.name, updated.value) == ("Category", "Equipment")


def test_missing_records_raise_clear_errors(object_service, attribute_service) -> None:
    with pytest.raises(RecordNotFoundError):
        object_service.move_object(404, None)
    with pytest.raises(RecordNotFoundError):
        object_service.create_object(parent_id=404)
    with pytest.raises(RecordNotFoundError):
        attribute_service.create_attribute(404, "Type", "Pump")
    with pytest.raises(RecordNotFoundError):
        attribute_service.delete_attribute(404)


def test_create_object_rejects_non_text_fields(object_service) -> None:
    with pytest.raises(ValidationError):
        object_service.create_object(name=123)  # type: ignore[arg-type]
