"""ObjectStatusService called directly.

Fixture: project and task statuses 1-6 (New, Backlog, Blocked, In Progress, Test/Review, Closed; 1 and 2 Backlog, 6
Closed), requirement statuses 1-5, requirement item statuses 1-10. Projects 1 and 2 and tasks 1 and 2 are in status 1,
requirements 1 and 2 and requirement items 1 and 2 in status 3. admin is user 1, a superuser.
"""
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.project import ListOfProjectStatus, Project
from NearBeach.models.requirement.requirement import ListOfRequirementStatus, Requirement
from NearBeach.models.requirement.requirement_item import ListOfRequirementItemStatus, RequirementItem
from NearBeach.models.task import ListOfTaskStatus, Task
from NearBeach.services.administration.ObjectStatusService import ObjectStatusService
from NearBeach.views.api_v1.user.user_initial_data_api_view import UserInitialDataView


class ObjectStatusServiceTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self):
        self.user = User.objects.get(username="admin")

    @staticmethod
    def service(destination="project", pk=0):
        return ObjectStatusService(destination=destination, location_id=pk)

    def request(self, data=None, query=None):
        return SimpleNamespace(data=data or {}, user=self.user, method="POST", query_params=query or {}, META={})

    @staticmethod
    def audit(object_type, object_id):
        return AuditLog.objects.filter(object_type=object_type, object_id=object_id)

    # --- reading -----------------------------------------------------------------------------------------------

    def test_list_is_in_order_and_has_the_fields_the_screens_use(self):
        data, http_status = self.service().get_list(self.request())

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in data], [1, 2, 3, 4, 5, 6])
        self.assertEqual(set(data[0]), {"id", "status", "higher_order_status", "sort_order", "object_count"})
        self.assertEqual(data[0]["higher_order_status"], {"value": "Backlog", "label": "Backlog"})

    def test_each_status_says_how_many_live_objects_are_in_it(self):
        Project.objects.filter(pk=2).update(status_id=4)
        Project.objects.create(
            title="Gone", status_id=4, is_deleted=True, change_user=self.user, creation_user=self.user,
            start_date="2030-01-01T00:00:00Z", end_date="2030-01-02T00:00:00Z",
        )

        data, _ = self.service().get_list(self.request())

        counts = {row["id"]: row["object_count"] for row in data}
        # Project 1 is in New, project 2 moved to In Progress, and a deleted project is not counted
        self.assertEqual(counts, {1: 1, 2: 0, 3: 0, 4: 1, 5: 0, 6: 0})

    def test_the_count_is_per_kind_of_object(self):
        # Requirement status 3 holds two requirements and nothing else - not the projects in project status 3
        data, _ = self.service("requirement").get_list(self.request())

        self.assertEqual({row["id"]: row["object_count"] for row in data}[3], 2)
        self.assertEqual({row["id"]: row["object_count"] for row in self.service("task").get_list(self.request())[0]}[1], 2)

    def test_retrieve_create_and_update_carry_the_count_too(self):
        self.assertEqual(self.service(pk=1).retrieve()[0]["object_count"], 2)
        self.assertEqual(self.service().create(self.request({"status": "Fresh"}))[0]["object_count"], 0)
        self.assertEqual(self.service(pk=1).update(self.request({"status": "Brand new"}))[0]["object_count"], 2)

    def test_listing_is_one_query_however_many_statuses(self):
        for index in range(5):
            self.service().create(self.request({"status": f"Extra {index}"}))

        with self.assertNumQueries(1):
            self.service().get_list(self.request())

    def test_each_kind_of_object_has_its_own_list(self):
        for destination, expected in (("project", 6), ("task", 6), ("requirement", 5), ("requirement_item", 10)):
            with self.subTest(destination):
                data, _ = self.service(destination).get_list(self.request())

                self.assertEqual(len(data), expected)

    def test_list_follows_the_sort_order_and_skips_deleted(self):
        ListOfProjectStatus.objects.filter(pk=1).update(sort_order=99)
        ListOfProjectStatus.objects.filter(pk=2).update(is_deleted=True)

        data, _ = self.service().get_list(self.request())

        self.assertEqual([row["id"] for row in data], [3, 4, 5, 6, 1])

    def test_retrieve(self):
        self.assertEqual(self.service(pk=3).retrieve()[0]["status"], "Blocked")
        self.assertEqual(self.service(pk=999).retrieve()[1], status.HTTP_404_NOT_FOUND)

    # --- creating ----------------------------------------------------------------------------------------------

    def test_create_goes_to_the_end_of_the_list(self):
        data, http_status = self.service().create(self.request({"status": "Waiting", "higher_order_status": "Blocked"}))

        self.assertEqual(http_status, status.HTTP_201_CREATED)
        self.assertEqual((data["status"], data["higher_order_status"]["value"], data["sort_order"]), ("Waiting", "Blocked", 7))
        created = ListOfProjectStatus.objects.get(pk=data["id"])
        self.assertEqual((created.change_user, created.creation_user), (self.user, self.user))

    def test_create_defaults_to_normal_and_trims_the_name(self):
        data, _ = self.service().create(self.request({"status": "  Waiting  "}))

        self.assertEqual((data["status"], data["higher_order_status"]["value"]), ("Waiting", "Normal"))

    def test_create_starts_an_empty_list_at_zero(self):
        ListOfTaskStatus.objects.update(is_deleted=True)

        data, _ = self.service("task").create(self.request({"status": "Only"}))

        self.assertEqual(data["sort_order"], 0)

    def test_create_rejects_bad_input_and_saves_nothing(self):
        before = ListOfProjectStatus.objects.count()

        for name, body in {
            "empty": {},
            "blank": {"status": "   "},
            "too long": {"status": "x" * 101},
            "duplicate": {"status": "in progress"},
            "bad higher order status": {"status": "Fine", "higher_order_status": "Sideways"},
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request(body))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(ListOfProjectStatus.objects.count(), before)

    def test_requirements_allow_50_characters_not_100(self):
        _, too_long = self.service("requirement").create(self.request({"status": "x" * 51}))
        _, fine = self.service("requirement").create(self.request({"status": "x" * 50}))
        _, project_fine = self.service("project").create(self.request({"status": "x" * 100}))

        self.assertEqual((too_long, fine, project_fine), (status.HTTP_400_BAD_REQUEST, status.HTTP_201_CREATED, status.HTTP_201_CREATED))

    def test_the_same_name_can_be_used_for_different_kinds_of_object_and_after_a_delete(self):
        ListOfTaskStatus.objects.filter(pk=4).update(is_deleted=True)

        self.assertEqual(self.service("task").create(self.request({"status": "In Progress"}))[1], status.HTTP_201_CREATED)
        self.assertEqual(self.service("requirement").create(self.request({"status": "Backlog"}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.service("task").create(self.request({"status": "Backlog"}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.service("project").create(self.request({"status": "Testing/Review"}))[1], status.HTTP_201_CREATED)

    # --- updating ----------------------------------------------------------------------------------------------

    def test_update_changes_only_what_is_sent_and_adds_no_row(self):
        before = ListOfProjectStatus.objects.count()

        data, http_status = self.service(pk=4).update(self.request({"higher_order_status": "Blocked"}))

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual((data["status"], data["higher_order_status"]["value"]), ("In Progress", "Blocked"))
        self.assertEqual(ListOfProjectStatus.objects.count(), before)

    def test_update_renames_and_accepts_its_own_name_in_another_case(self):
        data, _ = self.service(pk=4).update(self.request({"status": "IN PROGRESS"}))

        self.assertEqual(data["status"], "IN PROGRESS")

    def test_update_can_not_take_another_statuss_name(self):
        _, http_status = self.service(pk=4).update(self.request({"status": "closed"}))

        self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ListOfProjectStatus.objects.get(pk=4).status, "In Progress")

    def test_update_does_not_change_the_order(self):
        data, _ = self.service(pk=4).update(self.request({"status": "Working", "sort_order": 99}))

        self.assertEqual(data["sort_order"], 4)

    def test_update_unknown_or_deleted_is_404(self):
        ListOfProjectStatus.objects.filter(pk=4).update(is_deleted=True)

        self.assertEqual(self.service(pk=999).update(self.request({"status": "x"}))[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(pk=4).update(self.request({"status": "x"}))[1], status.HTTP_404_NOT_FOUND)

    # --- reordering --------------------------------------------------------------------------------------------

    def test_resort_re_indexes_in_the_order_given(self):
        data, http_status = self.service().resort(self.request({"order": [6, 5, 4, 3, 2, 1]}))

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in data], [6, 5, 4, 3, 2, 1])
        self.assertEqual([row["sort_order"] for row in data], [0, 1, 2, 3, 4, 5])

    def test_the_first_status_is_where_new_objects_start(self):
        self.service().resort(self.request({"order": [4, 1, 2, 3, 5, 6]}))

        first = ListOfProjectStatus.objects.filter(is_deleted=False).order_by("sort_order").first()
        self.assertEqual(first.pk, 4)

    def test_resort_rejects_a_list_that_is_not_every_status_once(self):
        for name, order in {
            "missing one": [1, 2, 3, 4, 5],
            "an extra": [1, 2, 3, 4, 5, 6, 7],
            "a duplicate": [1, 1, 2, 3, 4, 5],
            "another kind's id": [1, 2, 3, 4, 5, 999],
            "empty": [],
        }.items():
            with self.subTest(name):
                _, http_status = self.service().resort(self.request({"order": order}))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual([row.sort_order for row in ListOfProjectStatus.objects.order_by("pk")], [1, 2, 3, 4, 5, 6])

    def test_resort_rejects_the_wrong_shape(self):
        for name, body in {"no order": {}, "not a list": {"order": "1,2"}, "not ids": {"order": ["a", "b"]}}.items():
            with self.subTest(name):
                self.assertEqual(self.service().resort(self.request(body))[1], status.HTTP_400_BAD_REQUEST)

    # --- deleting ----------------------------------------------------------------------------------------------

    def test_delete_moves_the_objects_then_soft_deletes(self):
        data, http_status = self.service(pk=1).delete(self.request(query={"migration_status": "4"}))

        self.assertEqual((http_status, data), (status.HTTP_200_OK, {"migrated": 2}))
        self.assertTrue(ListOfProjectStatus.objects.get(pk=1).is_deleted)
        self.assertEqual(set(Project.objects.values_list("status_id", flat=True)), {4})
        self.assertEqual(self.service(pk=1).retrieve()[1], status.HTTP_404_NOT_FOUND)

    def test_delete_works_for_every_kind_of_object(self):
        for destination, pk, target, model in (
            ("task", 1, 4, Task),
            ("requirement", 3, 1, Requirement),
            ("requirement_item", 3, 1, RequirementItem),
        ):
            with self.subTest(destination):
                data, http_status = self.service(destination, pk).delete(self.request(query={"migration_status": str(target)}))

                self.assertEqual((http_status, data["migrated"]), (status.HTTP_200_OK, 2))
                self.assertEqual(set(model.objects.values_list("status_id", flat=True)), {target})

    def test_delete_also_moves_deleted_objects_so_none_is_left_in_a_deleted_status(self):
        Project.objects.filter(pk=1).update(is_deleted=True)

        data, _ = self.service(pk=1).delete(self.request(query={"migration_status": "4"}))

        self.assertEqual(data["migrated"], 2)
        self.assertFalse(Project.objects.filter(status_id=1).exists())

    def test_delete_leaves_other_statuses_objects_alone(self):
        Project.objects.filter(pk=2).update(status_id=3)

        data, _ = self.service(pk=1).delete(self.request(query={"migration_status": "4"}))

        self.assertEqual(data["migrated"], 1)
        self.assertEqual(Project.objects.get(pk=2).status_id, 3)

    def test_delete_needs_a_valid_status_to_move_to(self):
        ListOfProjectStatus.objects.filter(pk=3).update(is_deleted=True)

        for name, query in {
            "none": {},
            "not a number": {"migration_status": "abc"},
            "itself": {"migration_status": "1"},
            "unknown": {"migration_status": "999"},
            "a deleted one": {"migration_status": "3"},
            "another kind's": {"migration_status": "999"},
        }.items():
            with self.subTest(name):
                _, http_status = self.service(pk=1).delete(self.request(query=query))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(ListOfProjectStatus.objects.get(pk=1).is_deleted)
        self.assertEqual(set(Project.objects.values_list("status_id", flat=True)), {1})

    def test_the_last_status_can_not_be_deleted(self):
        ListOfProjectStatus.objects.exclude(pk__in=[1, 2]).update(is_deleted=True)
        self.service(pk=2).delete(self.request(query={"migration_status": "1"}))

        data, http_status = self.service(pk=1).delete(self.request(query={"migration_status": "2"}))

        self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)
        self.assertIn("at least one", data["detail"])
        self.assertFalse(ListOfProjectStatus.objects.get(pk=1).is_deleted)

    def test_delete_unknown_or_already_deleted_is_404(self):
        self.service(pk=1).delete(self.request(query={"migration_status": "4"}))

        self.assertEqual(self.service(pk=1).delete(self.request(query={"migration_status": "4"}))[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(pk=999).delete(self.request(query={"migration_status": "4"}))[1], status.HTTP_404_NOT_FOUND)

    # --- audit and caches --------------------------------------------------------------------------------------

    def test_writes_are_audited_under_the_status_name(self):
        data, _ = self.service().create(self.request({"status": "Audited"}))
        self.service(pk=data["id"]).update(self.request({"status": "Renamed"}))
        self.service(pk=data["id"]).update(self.request({"status": "Renamed"}))
        self.service(pk=data["id"]).delete(self.request(query={"migration_status": "4"}))

        actions = [entry.action for entry in self.audit("project_status", data["id"]).order_by("id")]
        self.assertEqual(actions, ["create", "update", "delete"])

    def test_resort_audits_only_the_statuses_that_moved(self):
        self.service().resort(self.request({"order": [1, 2, 3, 4, 6, 5]}))

        # sort_order was 1..6 in the fixture, so every row's new index (0..5) differs - except status 5, which is
        # still fifth in the list
        moved = AuditLog.objects.filter(object_type="project_status", action="update")
        self.assertEqual(sorted(moved.values_list("object_id", flat=True)), [1, 2, 3, 4, 6])
        self.service().resort(self.request({"order": [1, 2, 3, 4, 6, 5]}))
        self.assertEqual(AuditLog.objects.filter(object_type="project_status", action="update").count(), 5)

    def test_every_migrated_live_object_gets_an_audit_row_and_closing_is_named(self):
        Project.objects.filter(pk=2).update(is_deleted=True)

        self.service(pk=1).delete(self.request(query={"migration_status": "6"}))

        rows = AuditLog.objects.filter(object_type="project", action="close")
        self.assertEqual([row.object_id for row in rows], [1])
        self.assertEqual(rows[0].changes, {"status": {"old": "New", "new": "Closed"}})
        self.assertEqual(rows[0].username, "admin")
        self.assertFalse(AuditLog.objects.filter(object_type="project", object_id=2).exists())

    def test_migrating_to_a_normal_status_is_a_status_change(self):
        self.service(pk=1).delete(self.request(query={"migration_status": "4"}))

        self.assertEqual(
            set(AuditLog.objects.filter(object_type="project").values_list("action", flat=True)), {"status_change"}
        )

    def test_the_initial_data_cache_is_cleared_by_every_kind_of_write(self):
        def listed():
            return [row.status for row in UserInitialDataView._get_status()["project"]]

        listed()
        self.service().create(self.request({"status": "Fresh"}))
        self.assertIn("Fresh", listed())

        self.service(pk=4).update(self.request({"status": "Working"}))
        self.assertIn("Working", listed())

        self.service().resort(self.request({"order": [6, 5, 4, 3, 2, 1, 7]}))
        self.assertEqual(listed()[0], "Closed")

        self.service(pk=1).delete(self.request(query={"migration_status": "4"}))
        self.assertNotIn("New", listed())

    def test_the_other_status_tables_are_untouched_by_a_project_change(self):
        before = list(ListOfTaskStatus.objects.values_list("pk", "status", "sort_order", "is_deleted"))

        self.service().create(self.request({"status": "Only projects"}))
        self.service(pk=1).delete(self.request(query={"migration_status": "4"}))

        self.assertEqual(list(ListOfTaskStatus.objects.values_list("pk", "status", "sort_order", "is_deleted")), before)
        self.assertEqual(ListOfRequirementStatus.objects.count(), 5)
        self.assertEqual(ListOfRequirementItemStatus.objects.count(), 10)
