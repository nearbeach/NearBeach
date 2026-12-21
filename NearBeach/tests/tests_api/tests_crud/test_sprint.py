"""Tests for the sprint API: create, update, start/finish, members, story points and audit.

Fixture data: sprints 1 and 2 belong to projects 1 and 2, sprint 3 to requirement 1 (all Draft).
Projects 1 and 2, tasks and requirement items come from NearBeach_basic_setup.json; status 6 of a project is Closed.
"""
from NearBeach.models.audit_log import AuditLog
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.sprint.sprint import Sprint
from NearBeach.models.sprint.sprint_object_assignment import SprintObjectAssignment
from NearBeach.models.task import Task
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase
from NearBeach.tests.utils.find_first import find_first

SPRINT_URL = "/api/v1/sprint/"
DATES = {"start_date": "2030-01-01T00:00:00Z", "end_date": "2030-01-14T00:00:00Z"}


class SprintApiTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def make_sprint(self, **extra):
        body = {"title": "New sprint", "project": 1, **DATES, **extra}
        return self.client.post(SPRINT_URL, body, format="json")

    @staticmethod
    def audit(sprint_id):
        return AuditLog.objects.filter(object_type="sprint", object_id=sprint_id)

    def test_create_under_project_and_requirement_is_audited(self):
        for parent in ({"project": 1}, {"requirement": 1}):
            with self.subTest(parent=parent):
                body = {"title": f"S {parent}", **DATES, **parent}
                response = self.client.post(SPRINT_URL, body, format="json")
                self.assertEqual(response.status_code, 201, response.data)
                self.assertEqual(self.audit(response.data["id"]).get().action, "create")

    def test_create_rejects_bad_input(self):
        bad = [
            {"project": 1, "requirement": 1},
            {"project": None},
            {"end_date": "2029-01-01T00:00:00Z"},
            {"start_date": None},
        ]
        for extra in bad:
            with self.subTest(extra=extra):
                body = {"title": "Bad", "project": 1, **DATES, **extra}
                response = self.client.post(SPRINT_URL, body, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertFalse(Sprint.objects.filter(title="Bad").exists())

    def test_duplicate_title_under_same_parent_is_rejected(self):
        self.assertEqual(self.make_sprint().status_code, 201)
        self.assertEqual(self.make_sprint().status_code, 400)

    def test_update_checks_dates_and_audits_only_changes(self):
        response = self.client.patch(f"{SPRINT_URL}1/", {"end_date": "2000-01-01T00:00:00Z"}, format="json")
        self.assertEqual(response.status_code, 400)

        response = self.client.patch(f"{SPRINT_URL}1/", {"title": "Renamed"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(self.audit(1).get().changes), ["title"])

        self.client.patch(f"{SPRINT_URL}1/", {"title": "Renamed"}, format="json")
        self.assertEqual(self.audit(1).count(), 1)

    def test_start_and_finish_follow_the_order(self):
        self.assertEqual(self.client.post(f"{SPRINT_URL}1/finish/").status_code, 400)
        self.assertEqual(self.client.post(f"{SPRINT_URL}1/start/").status_code, 200)
        self.assertEqual(self.client.post(f"{SPRINT_URL}1/start/").status_code, 400)
        self.assertEqual(self.client.post(f"{SPRINT_URL}1/finish/").status_code, 200)
        self.assertEqual(Sprint.objects.get(pk=1).status, "Finished")
        self.assertEqual(self.audit(1).count(), 2)

    def test_finished_sprint_is_hidden_and_locked(self):
        self.client.post(f"{SPRINT_URL}1/start/")
        self.client.post(f"{SPRINT_URL}1/finish/")
        ids = [s["id"] for s in self.client.get(SPRINT_URL).data["results"]]
        self.assertNotIn(1, ids)
        ids = [s["id"] for s in self.client.get(f"{SPRINT_URL}?include_closed=true").data["results"]]
        self.assertIn(1, ids)
        self.assertEqual(self.client.delete(f"{SPRINT_URL}1/").status_code, 400)
        response = self.client.post(f"{SPRINT_URL}1/member/", {"object_type": "task", "object_id": [1]}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_members_can_be_added_once_and_removed_and_points_follow(self):
        task = Task.objects.filter(is_deleted=False).first()
        item = RequirementItem.objects.filter(is_deleted=False).first()
        sprint_id = self.make_sprint(title="Points").data["id"]
        Task.objects.filter(pk=task.pk).update(story_point=3)
        RequirementItem.objects.filter(pk=item.pk).update(story_point=5)

        for object_type, pk in (("task", task.pk), ("requirement_item", item.pk)):
            response = self.client.post(
                f"{SPRINT_URL}{sprint_id}/member/", {"object_type": object_type, "object_id": [pk]}, format="json"
            )
            self.assertEqual(response.status_code, 201, response.data)

        self.assertEqual(self.client.post(f"{SPRINT_URL}1/member/", {"object_type": "task", "object_id": [task.pk]}, format="json").status_code, 400)
        again = self.client.post(f"{SPRINT_URL}{sprint_id}/member/", {"object_type": "task", "object_id": [task.pk]}, format="json")
        self.assertEqual(again.status_code, 400)

        detail = self.client.get(f"{SPRINT_URL}{sprint_id}/").data
        self.assertEqual(len(detail["members"]), 2)
        self.assertEqual(detail["total_story_points"], 8)

        member = find_first(detail["members"], lambda m: m["object_type"] == "task", "task member")
        response = self.client.delete(f"{SPRINT_URL}{sprint_id}/member/{member['sprint_object_assignment_id']}/")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get(f"{SPRINT_URL}{sprint_id}/").data["total_story_points"], 5)
        self.assertTrue(SprintObjectAssignment.objects.get(pk=member["sprint_object_assignment_id"]).is_deleted)
        self.assertEqual(self.audit(sprint_id).filter(action="update").count(), 3)

    def test_unknown_member_object_is_rejected(self):
        response = self.client.post(f"{SPRINT_URL}1/member/", {"object_type": "task", "object_id": [99999]}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_potential_members_exclude_current_members(self):
        task = Task.objects.filter(is_deleted=False).first()
        self.client.post(f"{SPRINT_URL}1/member/", {"object_type": "task", "object_id": [task.pk]}, format="json")
        data = self.client.get(f"{SPRINT_URL}1/potential_member/?object_type=task").data
        self.assertNotIn(task.pk, [o["object_id"] for o in data])
        self.assertEqual(self.client.get(f"{SPRINT_URL}1/potential_member/?object_type=bad").status_code, 400)

    def test_delete_is_soft_and_audited(self):
        self.assertEqual(self.client.delete(f"{SPRINT_URL}2/").status_code, 204)
        self.assertTrue(Sprint.objects.get(pk=2).is_deleted)
        self.assertEqual(self.client.get(f"{SPRINT_URL}2/").status_code, 404)
        self.assertEqual(self.audit(2).get().action, "delete")

    def test_audit_endpoint(self):
        self.client.patch(f"{SPRINT_URL}1/", {"title": "X"}, format="json")
        self.assertEqual(self.client.get(f"{SPRINT_URL}1/audit/").data["count"], 1)


class SprintListQueryTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_list_query_count_does_not_grow_with_sprints(self):
        with self.assertNumQueries(self._count()):
            self.client.get(SPRINT_URL)
        for number in range(5):
            sprint = Sprint.objects.get(pk=1)
            sprint.pk = None
            sprint.title = f"Extra {number}"
            sprint.save()
        with self.assertNumQueries(self._count()):
            self.client.get(SPRINT_URL)

    def _count(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as queries:
            self.client.get(SPRINT_URL)
        return len(queries)


class SprintPointsTests(BaseApiClass, APITestCase):
    """Sprint 1 holds tasks 1 and 2 (fixture) - the list works the points out from the members"""
    username = "admin"
    password = "Test1234$"

    def listed(self, sprint_id):
        results = self.client.get(f"{SPRINT_URL}?include_closed=true").data["results"]
        return find_first(results, lambda s: s["id"] == sprint_id, f"sprint {sprint_id}")

    def test_list_points_follow_the_members_without_opening_the_sprint(self):
        Task.objects.filter(pk__in=[1, 2]).update(story_point=4)

        sprint = self.listed(1)
        self.assertEqual(sprint["total_story_points"], 8)
        self.assertEqual(sprint["completed_story_points"], 0)

    def test_removed_members_do_not_count(self):
        SprintObjectAssignment.objects.filter(sprint_id=1, task_id=2).update(is_deleted=True)

        self.assertEqual(self.listed(1)["total_story_points"], Task.objects.get(pk=1).story_point)

    def test_retrieve_says_what_the_user_may_do(self):
        self.assertEqual(self.client.get(f"{SPRINT_URL}1/").data["user_level"], 4)
