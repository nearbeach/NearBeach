"""Service tests for sprints: fixture sprints 1 and 2 (projects 1 and 2), 3 (requirement 1), all Draft."""
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.sprint.sprint import Sprint
from NearBeach.services.sprint.SprintMemberService import SprintMemberService
from NearBeach.services.sprint.SprintService import SprintService


class SprintServiceTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    @staticmethod
    def request(data=None, **query):
        return SimpleNamespace(
            data=data or {},
            query_params=query,
            user=User.objects.get(username="admin"),
            method="POST",
            META={},
        )

    def test_retrieve_unknown_and_deleted_sprint_is_404(self):
        self.assertEqual(SprintService("sprint", 999).retrieve(self.request())[1], 404)
        Sprint.objects.filter(pk=1).update(is_deleted=True)
        self.assertEqual(SprintService("sprint", 1).retrieve(self.request())[1], 404)

    def test_get_list_search_and_finished_filter(self):
        service = SprintService("sprint", 0)
        self.assertEqual(service.get_object_list(self.request(search="requirement-1")).count(), 1)
        Sprint.objects.filter(pk=1).update(status="Finished")
        self.assertNotIn(1, [s.pk for s in service.get_object_list(self.request())])
        self.assertIn(1, [s.pk for s in service.get_object_list(self.request(include_closed="true"))])

    def test_transition_writes_one_audit_row_and_wrong_state_writes_none(self):
        service = SprintService("sprint", 1)
        self.assertEqual(service.transition(self.request(), "Current", "Finished")[1], 400)
        self.assertFalse(AuditLog.objects.filter(object_type="sprint", object_id=1).exists())
        self.assertEqual(service.transition(self.request(), "Draft", "Current")[1], 200)
        entry = AuditLog.objects.get(object_type="sprint", object_id=1)
        self.assertIn("status", entry.changes)

    def test_bad_member_type_and_unknown_sprint(self):
        self.assertEqual(SprintMemberService("sprint", 0, parent_id=999).get_list(self.request())[1], 404)
        data, http_status = SprintMemberService("sprint", 0, parent_id=1).create(
            self.request({"object_type": "customer", "object_id": [1]})
        )
        self.assertEqual(http_status, 400)
