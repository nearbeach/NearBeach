"""Object status endpoints - behaviour. admin is a superuser. Fixture: project statuses 1-6, projects 1 and 2 in 1."""
from django.db import connection
from django.test.utils import CaptureQueriesContext

from NearBeach.models.project import ListOfProjectStatus, Project
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

ROOT = "/api/v1/administration/object_status"


class ObjectStatusApiTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_create_update_resort_delete_round_trip(self):
        created = self.client.post(f"{ROOT}/project/", {"status": "Waiting", "higher_order_status": "Blocked"}, format="json")
        self.assertEqual(created.status_code, 201)
        new_id = created.data["id"]

        updated = self.client.patch(f"{ROOT}/project/{new_id}/", {"higher_order_status": {"value": "Normal"}}, format="json")
        self.assertEqual((updated.status_code, updated.data["higher_order_status"]["value"]), (200, "Normal"))

        order = [new_id, 1, 2, 3, 4, 5, 6]
        resorted = self.client.post(f"{ROOT}/project/resort/", {"order": order}, format="json")
        self.assertEqual([row["id"] for row in resorted.data], order)
        self.assertEqual([row["id"] for row in self.client.get(f"{ROOT}/project/").data], order)

        deleted = self.client.delete(f"{ROOT}/project/1/?migration_status={new_id}")
        self.assertEqual((deleted.status_code, deleted.data), (200, {"migrated": 2}))
        self.assertEqual(set(Project.objects.values_list("status_id", flat=True)), {new_id})
        self.assertNotIn(1, [row["id"] for row in self.client.get(f"{ROOT}/project/").data])

    def test_a_status_of_another_kind_of_object_is_not_found_here(self):
        # Requirement statuses use ids 1-5 too, so use one only the project list has
        self.assertEqual(self.client.patch(f"{ROOT}/requirement/6/", {"status": "x"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"{ROOT}/requirement/6/?migration_status=1").status_code, 404)

    def test_a_status_to_move_to_must_belong_to_the_same_kind_of_object(self):
        # Requirement item status 9 does not exist for requirements
        response = self.client.delete(f"{ROOT}/requirement/1/?migration_status=9")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(ListOfProjectStatus.objects.get(pk=1).is_deleted)

    def test_an_unknown_kind_of_object_is_not_found(self):
        self.assertEqual(self.client.get(f"{ROOT}/banana/").status_code, 404)

    def test_the_initial_data_the_pages_use_sees_the_change(self):
        self.client.post(f"{ROOT}/project/", {"status": "Waiting"}, format="json")

        response = self.client.get("/api/v1/user/initial_data/")

        self.assertIn("Waiting", [row["status"] for row in response.data["object_status"]["project"]])

    def test_the_list_query_count_does_not_grow_with_rows(self):
        def count():
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get(f"{ROOT}/project/").status_code, 200)
            return len(queries)

        count()
        small = count()
        for index in range(5):
            self.client.post(f"{ROOT}/project/", {"status": f"Extra {index}"}, format="json")

        self.assertEqual(small, count())

    def test_a_form_body_works_too(self):
        response = self.client.post(f"{ROOT}/task/", {"status": "From a form", "higher_order_status": "Backlog"})

        self.assertEqual(response.status_code, 201)
