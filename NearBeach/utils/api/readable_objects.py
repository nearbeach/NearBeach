"""Which objects of one type a user may read, checked in bulk.

Used where a list shows other objects next to the one the permission decorator already checked (e.g. the
link list), so titles of objects the user can not open are not leaked. Mirrors the object permission rule:
group access through `ObjectAssignment` intersected with a `PermissionSet` level of at least read.
Child objects have no groups of their own and are checked through their parent.
"""
from typing import Any, Iterable

from django.db.models import Exists, OuterRef

from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.user import UserGroup
from NearBeach.utils.enums.permission_enums import PermissionLevel

# Object type -> (child model, column on the child holding its parent, parent type)
_CHILD_OBJECTS: dict[str, tuple[Any, str, str]] = {
    "card": (KanbanCard, "kanban_board_id", "kanban_board"),
    "kanban_card": (KanbanCard, "kanban_board_id", "kanban_board"),
    "change_task": (ChangeTask, "request_for_change_id", "request_for_change"),
    "requirement_item": (RequirementItem, "requirement_id", "requirement"),
}

# Object types that carry their own group access in `ObjectAssignment` (and a `PermissionSet` field of that name)
_GROUPED_OBJECTS = {"kanban_board", "project", "request_for_change", "requirement", "task"}


def _readable_group(user: Any, permission_field: str) -> Exists:
    """A group of the assignment row the user holds with at least read on `permission_field`"""
    return Exists(UserGroup.objects.filter(
        is_deleted=False,
        permission_set__is_deleted=False,
        username=user,
        group_id=OuterRef("group_id"),
        **{f"permission_set__{permission_field}__gte": PermissionLevel.READ_ONLY},
    ))


def _readable_grouped_ids(user: Any, object_type: str, ids: set[int]) -> set[int]:
    if not ids:
        return set()
    return set(
        ObjectAssignment.objects.filter(
            _readable_group(user, object_type),
            is_deleted=False,
            group_id__isnull=False,
            **{f"{object_type}_id__in": ids},
        ).values_list(f"{object_type}_id", flat=True)
    )


def get_readable_object_ids(user: Any, object_type: str, ids: Iterable[int]) -> set[int]:
    """Return the subset of `ids` (objects of `object_type`) the user may read. Unknown types read nothing."""
    wanted = {int(pk) for pk in ids if pk is not None}
    if not wanted:
        return set()

    if getattr(user, "is_superuser", False):
        return wanted

    if object_type in _GROUPED_OBJECTS:
        return _readable_grouped_ids(user, object_type, wanted)

    if object_type in _CHILD_OBJECTS:
        model, parent_column, parent_type = _CHILD_OBJECTS[object_type]
        child_to_parent = dict(
            model.objects.filter(is_deleted=False, pk__in=wanted).values_list("pk", parent_column)
        )
        readable_parents = _readable_grouped_ids(
            user, parent_type, {pk for pk in child_to_parent.values() if pk is not None}
        )
        return {child for child, parent in child_to_parent.items() if parent in readable_parents}

    return set()


def can_read_object(user: Any, object_type: str, object_id: int) -> bool:
    """True when the user may read one object"""
    return int(object_id) in get_readable_object_ids(user, object_type, [object_id])
