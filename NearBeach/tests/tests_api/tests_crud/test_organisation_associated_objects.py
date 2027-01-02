"""Behaviour of GET /api/v1/organisation/<id>/associated_objects/.

Fixture data (NearBeach_basic_setup.json), all in organisation 1:
 - "Administration" objects (project 1, task 1, requirement 1) are assigned to group 1
 - "QA Team" objects (project 2, task 2, requirement 2) are assigned to group 2
   by object assignments 32, 27 and 31
 - admin is in groups 1 and 2; team_leader is only in group 2
 - projects and tasks have status "New", requirements "In Progress"
"""
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.organisation import Organisation
from NearBeach.models.project import Project
from NearBeach.models.task import Task
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/organisation/1/associated_objects/"

ADMINISTRATION_OBJECTS = {("project", 1), ("task", 1), ("requirement", 1)}
QA_TEAM_OBJECTS = {("project", 2), ("task", 2), ("requirement", 2)}


def _objects(response):
    return {(row["object_type"], row["id"]) for row in response.data["results"]}


class AdminAssociatedObjectsTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_lists_every_project_task_and_requirement_of_the_organisation(self):
        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 6)
        self.assertEqual(_objects(response), ADMINISTRATION_OBJECTS | QA_TEAM_OBJECTS)

    def test_rows_have_the_documented_fields(self):
        row = self.client.get(URL).data["results"][0]

        self.assertEqual(set(row), {"id", "title", "status", "object_type"})

    def test_rows_carry_the_title_and_status_of_the_object(self):
        rows = {(row["object_type"], row["id"]): row for row in self.client.get(URL).data["results"]}

        self.assertEqual(rows[("project", 2)]["title"], "Project - QA Team")
        self.assertEqual(
            rows[("project", 2)]["status"],
            {"id": 1, "status": "New", "higher_order_status": {"value": "Backlog", "label": "Backlog"}},
        )
        self.assertEqual(rows[("requirement", 1)]["title"], "Requirement - Administration")
        self.assertEqual(rows[("requirement", 1)]["status"]["status"], "In Progress")

    def test_rows_are_sorted_by_title_across_object_types(self):
        titles = [row["title"] for row in self.client.get(URL).data["results"]]

        self.assertEqual(titles, sorted(titles))

    def test_an_object_the_user_can_reach_through_two_groups_is_listed_once(self):
        ObjectAssignment.objects.create(group_id=2, project_id=1, change_user_id=1, creation_user_id=1)

        response = self.client.get(URL)

        self.assertEqual(response.data["count"], 6)

    def test_soft_deleted_objects_are_left_out(self):
        Project.objects.filter(pk=1).update(is_deleted=True)
        Task.objects.filter(pk=2).update(is_deleted=True)

        response = self.client.get(URL)

        self.assertEqual(
            _objects(response),
            (ADMINISTRATION_OBJECTS | QA_TEAM_OBJECTS) - {("project", 1), ("task", 2)},
        )

    def test_objects_of_another_organisation_are_left_out(self):
        other = Organisation.objects.get(pk=1)
        other.pk = None
        other.name = "Another organisation"
        other.save()
        Project.objects.filter(pk=2).update(organisation=other)

        response = self.client.get(URL)

        self.assertNotIn(("project", 2), _objects(response))

    def test_results_are_paginated(self):
        response = self.client.get(URL)

        self.assertEqual(set(response.data), {"count", "next", "previous", "results"})


class TeamLeaderAssociatedObjectsTests(BaseApiClass, APITestCase):
    username = "team_leader"
    password = "Test1234$"

    def test_only_lists_objects_assigned_to_the_users_groups(self):
        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(_objects(response), QA_TEAM_OBJECTS)

    def test_an_object_whose_group_assignment_is_deleted_is_left_out(self):
        ObjectAssignment.objects.filter(pk=32).update(is_deleted=True)

        response = self.client.get(URL)

        self.assertEqual(_objects(response), QA_TEAM_OBJECTS - {("project", 2)})
