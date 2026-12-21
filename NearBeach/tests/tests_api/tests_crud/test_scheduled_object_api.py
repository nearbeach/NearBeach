"""Scheduled object endpoints as `admin` (groups 1 and 2, level 4). Fixture groups 1 and 2."""
from NearBeach.models.audit_log import AuditLog
from NearBeach.models.misc.misc import ScheduledObject
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from NearBeach.tests.tests_services.test_scheduled_object_service import body
from rest_framework.test import APITestCase


class ScheduledObjectApiTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"
    url = "/api/v1/scheduled_object/"

    def setUp(self):
        super().setUp()
        # The fixture ships scheduled objects of its own - the list test counts rows
        ScheduledObject.objects.all().delete()

    def test_create_retrieve_update_audit_delete_flow(self):
        created = self.client.post(self.url, body(), format="json")
        self.assertEqual(created.status_code, 201, created.content)
        pk = created.json()["id"]

        self.assertEqual(self.client.get(f"{self.url}{pk}/").json()["title"], "Weekly report")

        patched = self.client.patch(f"{self.url}{pk}/", {"is_active": False}, format="json")
        self.assertEqual((patched.status_code, patched.json()["is_active"]), (200, False))

        audit = self.client.get(f"{self.url}{pk}/audit/")
        self.assertEqual([row["action"] for row in audit.json()["results"]], ["update", "create"])

        self.assertEqual(self.client.delete(f"{self.url}{pk}/").status_code, 204)
        self.assertEqual(self.client.get(f"{self.url}{pk}/").status_code, 404)

    def test_invalid_create_returns_field_errors(self):
        response = self.client.post(self.url, body(frequency_attribute={}), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("frequency_attribute", response.json())
        self.assertFalse(AuditLog.objects.filter(object_type="scheduled_object").exists())

    def test_list_is_paginated_and_query_count_does_not_grow(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.post(self.url, body(), format="json")
        with CaptureQueriesContext(connection) as small:
            self.assertEqual(self.client.get(self.url).json()["count"], 1)
        for index in range(5):
            self.client.post(self.url, body(title=f"More {index}"), format="json")
        with CaptureQueriesContext(connection) as large:
            self.assertEqual(self.client.get(self.url).json()["count"], 6)
        self.assertEqual(len(small), len(large))
