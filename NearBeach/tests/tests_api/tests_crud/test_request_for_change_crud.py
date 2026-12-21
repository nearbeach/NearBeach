"""Tests for the request for change workflow: blank creation, editing, submit, approvals and status moves.

Fixture data: request for change 1 is in group 1 (led by dark_admin), request for change 2 is only in group 2
(no leader, so it approves itself). Both are Draft and fully filled out. `make_rfc` copies RFC 2 into other groups.
"""
from django.contrib.auth.models import User

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.models.request_for_change.request_for_change import (
    RequestForChange,
    RequestForChangeGroupApproval,
)
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from NearBeach.utils.enums.request_for_change_enums import RequestForChangeApproval, RequestForChangeStatus
from rest_framework.test import APITestCase

URL = "/api/v1/request_for_change/"


def make_rfc(group_ids):
    """A copy of the (complete) fixture RFC 2 that belongs to the given groups"""
    rfc = RequestForChange.objects.get(pk=2)
    rfc.pk = None
    rfc.save()
    for group_id in group_ids:
        ObjectAssignment.objects.create(group_id=group_id, request_for_change=rfc, change_user_id=1, creation_user_id=1)
    return rfc


class RequestForChangeCreateTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_create_only_needs_a_title_and_groups(self):
        response = self.client.post(URL, {"title": "Brand new RFC", "group_list": [2]}, format="json")

        self.assertEqual(response.status_code, 201)
        rfc = RequestForChange.objects.get(pk=response.data["id"])
        self.assertEqual(rfc.status, RequestForChangeStatus.DRAFT)
        self.assertIsNone(rfc.lead)
        self.assertIsNone(rfc.type)
        self.assertIsNone(rfc.implementation_start_date)
        self.assertEqual(response.data["status"]["value"], RequestForChangeStatus.DRAFT)
        self.assertTrue(AuditLog.objects.filter(object_type="request_for_change", object_id=rfc.pk).exists())

    def test_create_without_a_title_is_rejected(self):
        before = RequestForChange.objects.count()

        response = self.client.post(URL, {"group_list": [2]}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(RequestForChange.objects.count(), before)

    def test_blank_rfc_cannot_be_submitted(self):
        rfc_id = self.client.post(URL, {"title": "Brand new RFC", "group_list": [2]}, format="json").data["id"]

        response = self.client.post(f"{URL}{rfc_id}/submit/")

        self.assertEqual(response.status_code, 400)
        for field in ("description", "type", "lead", "implementation_start_date", "test_plan"):
            self.assertIn(field, response.data)
        self.assertEqual(RequestForChange.objects.get(pk=rfc_id).status, RequestForChangeStatus.DRAFT)

    def test_a_blank_rfc_can_be_filled_out_and_submitted(self):
        rfc_id = self.client.post(URL, {"title": "Brand new RFC", "group_list": [2]}, format="json").data["id"]
        body = {
            "description": "<p>Why</p>",
            "type": 2,
            "lead": 2,
            "implementation_start_date": "2026-01-01T00:00:00Z",
            "implementation_end_date": "2026-01-02T00:00:00Z",
            "implementation_release_date": "2026-01-03T00:00:00Z",
            "risk_and_impact_analysis": "risk",
            "implementation_plan": "plan",
            "backout_plan": "backout",
            "test_plan": "test",
        }

        patch = self.client.patch(f"{URL}{rfc_id}/", body, format="json")
        self.assertEqual(patch.status_code, 200, patch.data)
        self.assertEqual(patch.data["lead"]["id"], 2)

        submit = self.client.post(f"{URL}{rfc_id}/submit/")
        self.assertEqual(submit.status_code, 200, submit.data)
        # Group 2 has no leader - so it approves itself and the RFC is approved straight away
        self.assertEqual(submit.data["status"]["value"], RequestForChangeStatus.APPROVED)


class RequestForChangeEditTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_dates_must_run_in_order(self):
        for field, value in (
            ("implementation_end_date", "2000-01-01T00:00:00Z"),
            ("implementation_release_date", "2000-01-01T00:00:00Z"),
        ):
            with self.subTest(field=field):
                response = self.client.patch(f"{URL}1/", {field: value}, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

    def test_status_cannot_be_patched(self):
        self.client.patch(f"{URL}1/", {"status": 3}, format="json")

        self.assertEqual(RequestForChange.objects.get(pk=1).status, RequestForChangeStatus.DRAFT)

    def test_lead_must_be_in_one_of_the_groups(self):
        response = self.client.patch(f"{URL}1/", {"lead": User.objects.get(username="no_group").pk}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("lead", response.data)

    def test_lead_in_a_group_is_saved_and_audited(self):
        response = self.client.patch(f"{URL}1/", {"lead": 7}, format="json")

        self.assertEqual(response.status_code, 200)
        entry = AuditLog.objects.get(object_type="request_for_change", object_id=1)
        self.assertEqual(list(entry.changes), ["lead"])

    def test_only_a_draft_can_be_edited_except_the_lead(self):
        RequestForChange.objects.filter(pk=1).update(status=RequestForChangeStatus.STARTED)

        title = self.client.patch(f"{URL}1/", {"title": "Changed title"}, format="json")
        lead = self.client.patch(f"{URL}1/", {"lead": 7}, format="json")

        self.assertEqual(title.status_code, 400)
        self.assertEqual(lead.status_code, 200)
        self.assertNotEqual(RequestForChange.objects.get(pk=1).title, "Changed title")

    def test_delete_is_soft(self):
        response = self.client.delete(f"{URL}1/")

        self.assertEqual(response.status_code, 204)
        self.assertTrue(RequestForChange.objects.get(pk=1).is_deleted)
        self.assertEqual(self.client.get(f"{URL}1/").status_code, 404)


class RequestForChangeWorkflowTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    @staticmethod
    def approvals(rfc_id=1):
        return RequestForChangeGroupApproval.objects.filter(request_for_change_id=rfc_id, is_deleted=False)

    def test_submit_creates_an_approval_per_group_and_waits_for_the_leader(self):
        rfc = make_rfc([1, 2])

        response = self.client.post(f"{URL}{rfc.pk}/submit/")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"]["value"], RequestForChangeStatus.WAITING_FOR_APPROVAL)
        by_group = {a.group_id: a.approval for a in self.approvals(rfc.pk)}
        self.assertEqual(by_group[1], RequestForChangeApproval.WAITING)
        self.assertEqual(by_group[2], RequestForChangeApproval.APPROVED)

    def test_submit_without_any_leader_approves_straight_away(self):
        response = self.client.post(f"{URL}2/submit/")

        self.assertEqual(response.data["status"]["value"], RequestForChangeStatus.APPROVED)

    def test_submit_twice_is_rejected(self):
        self.client.post(f"{URL}1/submit/")

        self.assertEqual(self.client.post(f"{URL}1/submit/").status_code, 400)

    def test_submit_moves_change_tasks_into_waiting(self):
        self.client.post(f"{URL}1/submit/")

        for task in ChangeTask.objects.filter(request_for_change_id=1):
            self.assertEqual(task.status, RequestForChangeStatus.WAITING_FOR_APPROVAL)

    def test_a_group_leader_can_approve_and_it_approves_the_rfc(self):
        self.client.post(f"{URL}1/submit/")
        self.client.logout()
        self.client.login(username="dark_admin", password="Test1234$")

        listing = self.client.get(f"{URL}1/approvals/")
        self.assertEqual([row["can_approve"] for row in listing.data if row["group"]["id"] == 1], [True])

        response = self.client.post(f"{URL}1/approve/")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"]["value"], RequestForChangeStatus.APPROVED)
        self.assertFalse(self.approvals().filter(approval=RequestForChangeApproval.WAITING).exists())

    def test_a_non_leader_cannot_approve_or_reject(self):
        self.client.post(f"{URL}1/submit/")

        for action in ("approve", "reject"):
            with self.subTest(action=action):
                self.assertEqual(self.client.post(f"{URL}1/{action}/").status_code, 403)
        self.assertEqual(RequestForChange.objects.get(pk=1).status, RequestForChangeStatus.WAITING_FOR_APPROVAL)

    def test_approving_a_draft_is_rejected(self):
        self.client.logout()
        self.client.login(username="dark_admin", password="Test1234$")

        self.assertEqual(self.client.post(f"{URL}1/approve/").status_code, 400)

    def test_a_group_leader_can_reject(self):
        self.client.post(f"{URL}1/submit/")
        self.client.logout()
        self.client.login(username="dark_admin", password="Test1234$")

        response = self.client.post(f"{URL}1/reject/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(RequestForChange.objects.get(pk=1).status, RequestForChangeStatus.REJECTED)
        self.assertFalse(self.approvals().exclude(approval=RequestForChangeApproval.REJECTED).exists())
        for task in ChangeTask.objects.filter(request_for_change_id=1):
            self.assertEqual(task.status, RequestForChangeStatus.REJECTED)

    def test_a_rejected_rfc_goes_back_to_draft_and_can_be_resubmitted(self):
        self.client.post(f"{URL}1/submit/")
        self.client.logout()
        self.client.login(username="dark_admin", password="Test1234$")
        self.client.post(f"{URL}1/reject/")

        back = self.client.post(f"{URL}1/status/", {"status": RequestForChangeStatus.DRAFT}, format="json")

        self.assertEqual(back.status_code, 200)
        self.assertFalse(self.approvals().exists())
        again = self.client.post(f"{URL}1/submit/")
        self.assertEqual(again.status_code, 200)
        self.assertEqual(self.approvals().count(), 1)

    def test_status_follows_the_life_cycle(self):
        self.client.post(f"{URL}2/submit/")
        # An RFC only finishes once every change task is done
        ChangeTask.objects.filter(request_for_change_id=2).update(status=RequestForChangeStatus.FINISHED)

        for new_status in (
            RequestForChangeStatus.STARTED,
            RequestForChangeStatus.PAUSED,
            RequestForChangeStatus.STARTED,
            RequestForChangeStatus.READY_FOR_QA,
            RequestForChangeStatus.FINISHED,
        ):
            with self.subTest(new_status=new_status):
                response = self.client.post(f"{URL}2/status/", {"status": new_status}, format="json")
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(RequestForChange.objects.get(pk=2).status, new_status)

    def test_illegal_status_moves_are_rejected(self):
        for new_status in (
            RequestForChangeStatus.STARTED,  # Draft cannot start
            RequestForChangeStatus.APPROVED,  # approving has its own endpoint
            RequestForChangeStatus.WAITING_FOR_APPROVAL,
            99,
        ):
            with self.subTest(new_status=new_status):
                response = self.client.post(f"{URL}2/status/", {"status": new_status}, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(RequestForChange.objects.get(pk=2).status, RequestForChangeStatus.DRAFT)

    def test_a_finished_rfc_is_final(self):
        RequestForChange.objects.filter(pk=2).update(status=RequestForChangeStatus.FINISHED)

        response = self.client.post(f"{URL}2/status/", {"status": RequestForChangeStatus.STARTED}, format="json")

        self.assertEqual(response.status_code, 400)

    def test_workflow_steps_are_audited(self):
        self.client.post(f"{URL}1/submit/")

        entries = AuditLog.objects.filter(object_type="request_for_change", object_id=1)
        self.assertEqual(entries.filter(action="status_change").count(), 1)
        self.assertEqual(entries.get(action="status_change").changes["status"]["new"], RequestForChangeStatus.WAITING_FOR_APPROVAL)

    def test_closed_rfcs_are_hidden_from_the_list_unless_asked_for(self):
        RequestForChange.objects.filter(pk=2).update(status=RequestForChangeStatus.FINISHED)

        hidden = [row["id"] for row in self.client.get(URL).data["results"]]
        shown = [row["id"] for row in self.client.get(f"{URL}?show_closed=true").data["results"]]

        self.assertNotIn(2, hidden)
        self.assertIn(2, shown)

    def test_unknown_rfc_is_a_404_for_every_workflow_action(self):
        for action in ("submit", "approve", "reject", "status"):
            with self.subTest(action=action):
                self.assertEqual(self.client.post(f"{URL}999/{action}/", {"status": 1}, format="json").status_code, 404)
