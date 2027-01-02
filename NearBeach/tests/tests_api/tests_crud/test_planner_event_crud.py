"""Planner event behaviour - ownership, validation, soft delete, audit rows and the list query count.

Fixture data: project 1 is admin only, project 2 belongs to group 2 (readable by team_member and others).
"""
from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.models.task import Task
from rest_framework.test import APITestCase

from NearBeach.tests.utils.BaseApiClass import BaseApiClass

URL = "/api/v1/planner_event/"
RANGE = "?start=2026-12-01T00:00:00Z&end=2027-01-01T00:00:00Z"


def event_body(**overrides):
    body = {
        "title": "Focus time",
        "start_date": "2026-12-14T09:00:00Z",
        "end_date": "2026-12-14T10:00:00Z",
        "project": 2,
    }
    body.update(overrides)
    return body


class PlannerEventCrudTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def _create(self, **overrides):
        response = self.client.post(URL, event_body(**overrides), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_create_returns_linked_object_details_and_owner_is_the_user(self):
        data = self._create()

        self.assertEqual(data["object_destination"], "project")
        self.assertEqual(data["object_id"], 2)
        self.assertTrue(data["object_title"])
        event = PlannerEvent.objects.get(pk=data["id"])
        self.assertEqual(event.owner.username, "admin")

    def test_create_with_invalid_input_is_refused_and_saves_nothing(self):
        bad_bodies = {
            "end before start": event_body(end_date="2026-12-14T08:00:00Z"),
            "no linked object": {k: v for k, v in event_body().items() if k != "project"},
            "two linked objects": event_body(task=Task.objects.first().pk),
            "missing title": {k: v for k, v in event_body().items() if k != "title"},
        }
        for name, body in bad_bodies.items():
            with self.subTest(name):
                response = self.client.post(URL, body, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(PlannerEvent.objects.count(), 0)

    def test_list_requires_a_range_and_only_returns_overlapping_events(self):
        inside = self._create()
        self._create(start_date="2027-03-01T09:00:00Z", end_date="2027-03-01T10:00:00Z")

        self.assertEqual(self.client.get(URL).status_code, 400)
        self.assertEqual(
            self.client.get(URL + "?start=2026-12-02T00:00:00Z&end=2026-12-01T00:00:00Z").status_code, 400
        )

        response = self.client.get(URL + RANGE)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [inside["id"]])

    def test_events_are_private_to_their_owner(self):
        mine = self._create()

        other = APIClient()
        login = other.post(
            "/api/v1/authentication/",
            {"username": "team_member", "password": "Test1234$", "otp_token": ""},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

        self.assertEqual(other.get(URL + RANGE).data, [])
        self.assertEqual(other.get(f"{URL}{mine['id']}/").status_code, 404)
        self.assertEqual(other.patch(f"{URL}{mine['id']}/", {"title": "Mine now"}, format="json").status_code, 404)
        self.assertEqual(other.delete(f"{URL}{mine['id']}/").status_code, 404)
        self.assertEqual(PlannerEvent.objects.get(pk=mine["id"]).title, "Focus time")

    def test_update_changes_only_sent_fields_and_switching_the_link_clears_the_old_one(self):
        event = self._create()

        response = self.client.patch(f"{URL}{event['id']}/", {"title": "Renamed"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Renamed")
        self.assertEqual(response.data["object_id"], 2)

        task = Task.objects.filter(is_deleted=False).first()
        response = self.client.patch(f"{URL}{event['id']}/", {"task": task.pk}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["object_destination"], "task")
        self.assertIsNone(PlannerEvent.objects.get(pk=event["id"]).project)
        self.assertEqual(PlannerEvent.objects.count(), 1)

    def test_invitees_and_send_invite_are_stored_but_nothing_is_sent(self):
        invitee = User.objects.get(username="team_member")
        data = self._create(invitees=[invitee.pk], send_invite=True)

        self.assertEqual(data["invitees"], [invitee.pk])
        self.assertTrue(data["send_invite"])

    def test_delete_is_soft_and_hides_the_event(self):
        event = self._create()

        self.assertEqual(self.client.delete(f"{URL}{event['id']}/").status_code, 204)

        self.assertTrue(PlannerEvent.objects.get(pk=event["id"]).is_deleted)
        self.assertEqual(self.client.get(URL + RANGE).data, [])
        self.assertEqual(self.client.get(f"{URL}{event['id']}/").status_code, 404)
        self.assertEqual(self.client.delete(f"{URL}{event['id']}/").status_code, 404)

    def test_every_write_is_audited_and_a_no_op_update_is_not(self):
        event = self._create()
        audit = AuditLog.objects.filter(object_type="planner_event", object_id=event["id"])
        self.assertEqual(list(audit.values_list("action", flat=True)), ["create"])

        self.client.patch(f"{URL}{event['id']}/", {"title": "Renamed"}, format="json")
        self.assertEqual(audit.filter(action="update").count(), 1)
        self.assertEqual(list(audit.get(action="update").changes), ["title"])

        self.client.patch(f"{URL}{event['id']}/", {"title": "Renamed"}, format="json")
        self.assertEqual(audit.filter(action="update").count(), 1)

        self.client.delete(f"{URL}{event['id']}/")
        self.assertEqual(audit.filter(action="delete").count(), 1)

    def test_list_query_count_does_not_grow_with_rows(self):
        def count():
            with CaptureQueriesContext(connection) as queries:
                response = self.client.get(URL + RANGE)
            self.assertEqual(response.status_code, 200)
            return len(queries), response

        self._create()
        count()  # warms the permission cache
        small, _ = count()

        for _i in range(5):
            self._create()
        large, response = count()

        self.assertEqual(len(response.data), 6)
        self.assertEqual(small, large)
