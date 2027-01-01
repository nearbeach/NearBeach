"""List endpoints must not run a query per row - the count stays flat however many rows come back"""
from django.db import connection
from django.test.utils import CaptureQueriesContext

from NearBeach.models.customer import Customer
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.project import Project
from NearBeach.models.request_for_change.change_task import ChangeTask, ChangeTaskBlock
from NearBeach.models.request_for_change.request_for_change import RequestForChange
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ListQueryCountTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def _count(self, url):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return len(queries), response

    def test_project_list_query_count_does_not_grow_with_rows(self):
        _, response = self._count("/api/v1/project/")
        rows = len(response.data["results"])
        self.assertGreater(rows, 1)

        small, _ = self._count("/api/v1/project/")
        for project in Project.objects.filter(is_deleted=False)[:rows]:
            project.pk = None
            project.title = f"{project.title} copy"
            project.save()
        large, _ = self._count("/api/v1/project/")

        self.assertEqual(small, large)

    def test_customer_list_query_count_does_not_grow_with_rows(self):
        # First request warms the permission cache - later ones skip its queries
        _, response = self._count("/api/v1/organisation/1/customer/")
        small, response = self._count("/api/v1/organisation/1/customer/")
        rows = len(response.data["results"])
        self.assertGreater(rows, 1)

        for customer in Customer.objects.filter(organisation_id=1, is_deleted=False):
            customer.pk = None
            customer.save()
        large, _ = self._count("/api/v1/organisation/1/customer/")

        self.assertEqual(small, large)

    def test_organisation_associated_objects_query_count_does_not_grow_with_rows(self):
        url = "/api/v1/organisation/1/associated_objects/"
        # First request warms the permission cache - later ones skip its queries
        self._count(url)
        small, response = self._count(url)
        rows = response.data["count"]
        self.assertGreater(rows, 1)

        for project in Project.objects.filter(organisation_id=1, is_deleted=False):
            project.pk = None
            project.save()
            ObjectAssignment.objects.create(group_id=1, project=project, change_user_id=1, creation_user_id=1)
        # New group access rows reset the permission cache - warm it again before counting
        self._count(url)
        large, response = self._count(url)

        self.assertGreater(response.data["count"], rows)
        self.assertEqual(small, large)

    def test_request_for_change_list_query_count_does_not_grow_with_rows(self):
        _, response = self._count("/api/v1/request_for_change/")
        self.assertGreater(len(response.data["results"]), 1)

        small, _ = self._count("/api/v1/request_for_change/")
        for rfc in RequestForChange.objects.filter(is_deleted=False):
            rfc.pk = None
            rfc.save()
            ObjectAssignment.objects.create(
                group_id=1, request_for_change=rfc, change_user_id=1, creation_user_id=1
            )
        # New group access rows reset the permission cache - warm it again before counting
        self._count("/api/v1/request_for_change/")
        large, response = self._count("/api/v1/request_for_change/")

        self.assertGreater(len(response.data["results"]), 2)
        self.assertEqual(small, large)

    def test_change_task_list_query_count_does_not_grow_with_rows(self):
        url = "/api/v1/request_for_change/2/change_task/"
        self._count(url)
        small, _ = self._count(url)

        first = ChangeTask.objects.get(pk=2)
        for _ in range(4):
            task = ChangeTask.objects.get(pk=2)
            task.pk = None
            task.save()
            ChangeTaskBlock.objects.create(change_task_blocks=first, blocked_change_task=task, change_user_id=1, creation_user_id=1)
        large, response = self._count(url)

        self.assertEqual(len(response.data), 5)
        self.assertEqual(small, large)
