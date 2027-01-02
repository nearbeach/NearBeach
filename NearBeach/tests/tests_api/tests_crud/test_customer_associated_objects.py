"""Behaviour of GET /api/v1/organisation/<id>/customer/<id>/associated_objects/.

Fixture data (NearBeach_basic_setup.json), all in organisation 1:
 - customers 1 and 2 belong to organisation 1; organisation 2 does not exist
 - "Administration" objects (project 1, task 1, requirement 1) are assigned to group 1
 - "QA Team" objects (project 2, task 2, requirement 2) are assigned to group 2
 - admin is in groups 1 and 2; team_leader is only in group 2
 - no object is linked to a customer in the fixture, so the tests add the links
"""
from NearBeach.models.customer import Customer
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.project import Project
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/organisation/1/customer/1/associated_objects/"


def _objects(response):
    return {(row["object_type"], row["id"]) for row in response.data["results"]}


def _link_to_customer(customer_id, **object_ids):
    ObjectAssignment.objects.create(customer_id=customer_id, change_user_id=1, creation_user_id=1, **object_ids)


class AdminCustomerAssociatedObjectsTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_a_customer_with_no_links_has_no_objects(self):
        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_lists_only_the_objects_linked_to_that_customer(self):
        _link_to_customer(1, project_id=2)
        _link_to_customer(1, task_id=1)
        _link_to_customer(1, requirement_id=2)
        _link_to_customer(2, project_id=1)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(_objects(response), {("project", 2), ("task", 1), ("requirement", 2)})

    def test_rows_have_the_same_fields_as_the_organisation_list(self):
        _link_to_customer(1, project_id=2)

        row = self.client.get(URL).data["results"][0]

        self.assertEqual(set(row), {"id", "title", "status", "object_type"})
        self.assertEqual(row["title"], "Project - QA Team")
        self.assertEqual(row["status"]["status"], "New")

    def test_deleted_links_and_deleted_objects_are_left_out(self):
        _link_to_customer(1, project_id=1)
        _link_to_customer(1, project_id=2)
        ObjectAssignment.objects.filter(customer_id=1, project_id=1).update(is_deleted=True)
        _link_to_customer(1, task_id=1)
        Project.objects.filter(pk=2).update(is_deleted=True)

        response = self.client.get(URL)

        self.assertEqual(_objects(response), {("task", 1)})

    def test_a_customer_of_another_organisation_is_not_found(self):
        Customer.objects.filter(pk=1).update(organisation_id=None)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 404)

    def test_a_deleted_customer_is_not_found(self):
        Customer.objects.filter(pk=1).update(is_deleted=True)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 404)

    def test_results_are_paginated(self):
        response = self.client.get(URL)

        self.assertEqual(set(response.data), {"count", "next", "previous", "results"})


class TeamLeaderCustomerAssociatedObjectsTests(BaseApiClass, APITestCase):
    username = "team_leader"
    password = "Test1234$"

    def test_only_lists_linked_objects_the_users_groups_can_see(self):
        _link_to_customer(1, project_id=1)
        _link_to_customer(1, project_id=2)
        _link_to_customer(1, task_id=2)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(_objects(response), {("project", 2), ("task", 2)})
