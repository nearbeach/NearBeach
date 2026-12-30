"""Tests for `utils/api/readable_objects.py`, the bulk read check behind the link list redaction (nearbeach-1661).

Fixture data: for project, task, requirement, kanban board and request for change, object 1 is only in the
Administration group (group 1) and object 2 is in the QA group (group 2), which team_leader belongs to.
Requirement item, kanban card and change task 1 / 2 sit under parent 1 / 2.
"""
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from NearBeach.models.permission.permission_set import PermissionSet
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.user import UserGroup
from NearBeach.utils.api.readable_objects import can_read_object, get_readable_object_ids

ALL_TYPES = (
    "project", "task", "requirement", "kanban_board", "request_for_change",
    "requirement_item", "card", "kanban_card", "change_task",
)


class ReadableObjectTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self) -> None:
        cache.clear()
        self.leader = User.objects.get(username="team_leader")

    def test_only_objects_in_the_users_groups_are_readable(self) -> None:
        for object_type in ALL_TYPES:
            with self.subTest(object_type):
                self.assertEqual(get_readable_object_ids(self.leader, object_type, [1, 2]), {2})

    def test_a_superuser_reads_everything(self) -> None:
        admin = User.objects.get(username="admin")

        self.assertEqual(get_readable_object_ids(admin, "task", [1, 2]), {1, 2})

    def test_a_permission_level_of_zero_reads_nothing(self) -> None:
        PermissionSet.objects.filter(
            pk__in=UserGroup.objects.filter(username=self.leader).values("permission_set_id")
        ).update(requirement=0)

        # Requirement items are read through the requirement level
        self.assertFalse(can_read_object(self.leader, "requirement", 2))
        self.assertFalse(can_read_object(self.leader, "requirement_item", 2))
        self.assertTrue(can_read_object(self.leader, "task", 2))

    def test_a_removed_group_membership_reads_nothing(self) -> None:
        UserGroup.objects.filter(username=self.leader).update(is_deleted=True)

        self.assertEqual(get_readable_object_ids(self.leader, "project", [1, 2]), set())

    def test_deleted_child_objects_are_not_readable(self) -> None:
        RequirementItem.objects.filter(pk=2).update(is_deleted=True)

        self.assertFalse(can_read_object(self.leader, "requirement_item", 2))

    def test_unknown_types_and_empty_input_read_nothing(self) -> None:
        self.assertEqual(get_readable_object_ids(self.leader, "banana", [1, 2]), set())
        self.assertEqual(get_readable_object_ids(self.leader, "task", []), set())

    def test_one_query_per_type_whatever_the_number_of_ids(self) -> None:
        with self.assertNumQueries(1):
            get_readable_object_ids(self.leader, "task", range(1, 200))
        with self.assertNumQueries(2):
            get_readable_object_ids(self.leader, "requirement_item", range(1, 200))
