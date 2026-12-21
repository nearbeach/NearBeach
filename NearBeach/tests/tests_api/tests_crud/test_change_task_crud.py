"""Tests for the change tasks (run sheet) of a request for change.

Fixture data: change task 1 belongs to request for change 1 (group 1: admin, dark_admin), change task 2 to request
for change 2 (group 2: admin, team_leader, team_member, ...). Both requests for change are Draft. Group 2 has no leader,
so submitting request for change 2 approves it straight away.
"""
from NearBeach.models.audit_log import AuditLog
from NearBeach.models.request_for_change.change_task import ChangeTask, ChangeTaskBlock
from NearBeach.models.request_for_change.request_for_change import RequestForChange
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from NearBeach.utils.enums.request_for_change_enums import RequestForChangeStatus
from rest_framework.test import APITestCase

RFC_URL = "/api/v1/request_for_change/"
LIST_URL = "/api/v1/request_for_change/2/change_task/"
TEAM_LEADER = 2
TEAM_MEMBER = 3


def task_body(**overrides):
    return {
        "title": "Back up the database",
        "description": "<p>Take a dump</p>",
        "start_date": "2026-03-01T09:00:00Z",
        "end_date": "2026-03-01T10:00:00Z",
        "assigned_user": TEAM_LEADER,
        "qa_user": TEAM_MEMBER,
        **overrides,
    }


class ChangeTaskBase(BaseApiClass):
    username = "admin"
    password = "Test1234$"

    def create_task(self, **overrides):
        response = self.client.post(LIST_URL, task_body(**overrides), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def run_rfc(self):
        """Submit request for change 2 (approved at once) and start it"""
        self.assertEqual(self.client.post(f"{RFC_URL}2/submit/").status_code, 200)
        response = self.client.post(f"{RFC_URL}2/status/", {"status": RequestForChangeStatus.STARTED}, format="json")
        self.assertEqual(response.status_code, 200, response.data)


class ChangeTaskCrudTests(ChangeTaskBase, APITestCase):
    def test_list_only_has_the_tasks_of_the_request_for_change(self):
        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [2])

    def test_a_single_task_carries_the_groups_of_its_request_for_change_but_a_list_does_not(self):
        single = self.client.get(f"{LIST_URL}2/").data
        listed = self.client.get(LIST_URL).data[0]

        self.assertEqual([group["id"] for group in single["parent_group_list"]], [2])
        self.assertNotIn("parent_group_list", listed)

    def test_create_works_out_the_seconds_and_starts_as_draft(self):
        response = self.client.post(LIST_URL, task_body(), format="json")

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["seconds"], 3600)
        self.assertEqual(response.data["status"]["value"], RequestForChangeStatus.DRAFT)
        self.assertEqual(response.data["request_for_change"], 2)
        self.assertEqual(response.data["assigned_user"]["id"], TEAM_LEADER)
        self.assertEqual(response.data["required_by"], "Stakeholder(s)")
        task = ChangeTask.objects.get(pk=response.data["id"])
        self.assertEqual(task.creation_user.username, "admin")

    def test_create_moves_the_request_for_change_dates(self):
        ChangeTask.objects.filter(pk=2).update(is_deleted=True)  # the fixture task starts in 2023
        self.create_task()

        rfc = RequestForChange.objects.get(pk=2)
        self.assertEqual(rfc.implementation_start_date.isoformat(), "2026-03-01T09:00:00+00:00")
        self.assertEqual(rfc.implementation_end_date.isoformat(), "2026-03-01T10:00:00+00:00")

    def test_the_request_for_change_spans_all_of_its_tasks_and_keeps_the_release_gap(self):
        rfc = RequestForChange.objects.get(pk=2)
        gap = rfc.implementation_release_date - rfc.implementation_end_date
        ChangeTask.objects.filter(pk=2).update(is_deleted=True)  # the fixture task starts in 2023
        self.create_task()
        self.create_task(start_date="2026-03-02T09:00:00Z", end_date="2026-03-05T10:00:00Z")

        rfc = RequestForChange.objects.get(pk=2)
        self.assertEqual(rfc.implementation_start_date.isoformat(), "2026-03-01T09:00:00+00:00")
        self.assertEqual(rfc.implementation_end_date.isoformat(), "2026-03-05T10:00:00+00:00")
        self.assertEqual(rfc.implementation_release_date - rfc.implementation_end_date, abs(gap))

    def test_bad_input_is_rejected_and_nothing_is_saved(self):
        before = ChangeTask.objects.count()
        for name, overrides in {
            "no title": {"title": ""},
            "end before start": {"end_date": "2026-02-01T00:00:00Z"},
            "no assigned user": {"assigned_user": None},
            "user outside the groups": {"qa_user": 6},
            "unknown user": {"assigned_user": 9999},
        }.items():
            with self.subTest(name):
                response = self.client.post(LIST_URL, task_body(**overrides), format="json")
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(ChangeTask.objects.count(), before)

    def test_update_changes_only_what_was_sent_and_recalculates_seconds(self):
        task_id = self.create_task()

        response = self.client.patch(
            f"{LIST_URL}{task_id}/", {"end_date": "2026-03-01T11:00:00Z", "is_downtime": True}, format="json"
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["seconds"], 7200)
        self.assertTrue(response.data["is_downtime"])
        self.assertEqual(response.data["title"], "Back up the database")
        self.assertEqual(ChangeTask.objects.filter(title="Back up the database").count(), 1)

    def test_status_cannot_be_patched(self):
        self.client.patch(f"{LIST_URL}2/", {"status": RequestForChangeStatus.FINISHED}, format="json")

        self.assertEqual(ChangeTask.objects.get(pk=2).status, RequestForChangeStatus.DRAFT)

    def test_delete_is_soft_and_the_dates_follow(self):
        task_id = self.create_task(start_date="2026-04-01T09:00:00Z", end_date="2026-04-02T09:00:00Z")

        response = self.client.delete(f"{LIST_URL}{task_id}/")

        self.assertEqual(response.status_code, 204)
        self.assertTrue(ChangeTask.objects.get(pk=task_id).is_deleted)
        self.assertEqual(self.client.get(f"{LIST_URL}{task_id}/").status_code, 404)
        self.assertNotIn(task_id, [row["id"] for row in self.client.get(LIST_URL).data])
        self.assertEqual(RequestForChange.objects.get(pk=2).implementation_end_date.year, 2023)

    def test_a_task_of_another_request_for_change_is_not_reachable_through_this_one(self):
        for method in ("get", "patch", "delete"):
            with self.subTest(method):
                response = getattr(self.client, method)(f"{LIST_URL}1/")
                self.assertEqual(response.status_code, 404)

    def test_the_run_sheet_is_frozen_once_the_request_for_change_leaves_draft(self):
        task_id = self.create_task()
        self.client.post(f"{RFC_URL}2/submit/")

        self.assertEqual(self.client.post(LIST_URL, task_body(), format="json").status_code, 400)
        self.assertEqual(self.client.patch(f"{LIST_URL}{task_id}/", {"title": "Later"}, format="json").status_code, 400)
        self.assertEqual(self.client.delete(f"{LIST_URL}{task_id}/").status_code, 400)
        self.assertFalse(ChangeTask.objects.get(pk=task_id).is_deleted)

    def test_unknown_request_for_change_is_a_404(self):
        self.assertEqual(self.client.get("/api/v1/request_for_change/999/change_task/").status_code, 404)
        self.assertEqual(self.client.post("/api/v1/request_for_change/999/change_task/", task_body(), format="json").status_code, 404)

    def test_a_deleted_request_for_change_hides_its_change_tasks(self):
        self.client.delete(f"{RFC_URL}2/")

        self.assertEqual(self.client.get(LIST_URL).status_code, 404)


class ChangeTaskAuditTests(ChangeTaskBase, APITestCase):
    @staticmethod
    def entries(task_id):
        return AuditLog.objects.filter(object_type="change_task", object_id=task_id)

    def test_create_update_and_delete_are_audited(self):
        task_id = self.create_task()
        self.client.patch(f"{LIST_URL}{task_id}/", {"title": "Renamed"}, format="json")
        self.client.delete(f"{LIST_URL}{task_id}/")

        self.assertEqual(
            sorted(self.entries(task_id).values_list("action", flat=True)), ["create", "delete", "update"]
        )
        update = self.entries(task_id).get(action="update")
        self.assertEqual(list(update.changes), ["title"])

    def test_a_no_op_update_writes_nothing(self):
        task_id = self.create_task()

        self.client.patch(f"{LIST_URL}{task_id}/", {"title": "Back up the database"}, format="json")

        self.assertFalse(self.entries(task_id).filter(action="update").exists())

    def test_a_change_task_moving_the_request_for_change_dates_audits_that_too(self):
        self.create_task(end_date="2027-01-01T00:00:00Z")

        entry = AuditLog.objects.filter(object_type="request_for_change", object_id=2).get()
        self.assertIn("implementation_end_date", entry.changes)

    def test_the_audit_endpoint_lists_the_entries(self):
        task_id = self.create_task()

        response = self.client.get(f"{LIST_URL}{task_id}/audit/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["action"] for row in response.data["results"]], ["create"])


<<<<<<<
class ChangeTaskStatusTests(ChangeTaskBase, APITestCase):
    def status_of(self, task_id):
=======
class ChangeTaskStatusTests(ChangeTaskBase):
    @staticmethod
    def status_of(task_id):
>>>>>>>
        return ChangeTask.objects.get(pk=task_id).status

    def move(self, task_id, new_status):
        return self.client.post(f"{LIST_URL}{task_id}/status/", {"status": new_status}, format="json")

    def test_tasks_cannot_move_until_the_request_for_change_is_started(self):
        response = self.move(2, RequestForChangeStatus.STARTED)

        self.assertEqual(response.status_code, 423)

    def test_submitting_approves_the_tasks_and_a_started_run_lets_them_move(self):
        self.run_rfc()

        self.assertEqual(self.status_of(2), RequestForChangeStatus.APPROVED)
        for new_status in (
            RequestForChangeStatus.STARTED,
            RequestForChangeStatus.PAUSED,
            RequestForChangeStatus.STARTED,
            RequestForChangeStatus.READY_FOR_QA,
            RequestForChangeStatus.FINISHED,
        ):
            with self.subTest(new_status=new_status):
                response = self.move(2, new_status)
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(self.status_of(2), new_status)

    def test_illegal_moves_are_rejected(self):
        self.run_rfc()

        for new_status in (RequestForChangeStatus.FINISHED, RequestForChangeStatus.DRAFT, RequestForChangeStatus.APPROVED, 99):
            with self.subTest(new_status=new_status):
                self.assertEqual(self.move(2, new_status).status_code, 400)
        self.assertEqual(self.status_of(2), RequestForChangeStatus.APPROVED)

    def test_status_moves_are_audited(self):
        self.run_rfc()
        self.move(2, RequestForChangeStatus.STARTED)

        entry = AuditLog.objects.get(object_type="change_task", object_id=2, action="status_change")
        self.assertEqual(entry.changes["status"]["new"], RequestForChangeStatus.STARTED)

    def test_the_request_for_change_can_only_finish_once_every_task_is_done(self):
        self.run_rfc()

        blocked = self.client.post(f"{RFC_URL}2/status/", {"status": RequestForChangeStatus.FINISHED}, format="json")
        self.move(2, RequestForChangeStatus.STARTED)
        self.move(2, RequestForChangeStatus.FINISHED)
        done = self.client.post(f"{RFC_URL}2/status/", {"status": RequestForChangeStatus.FINISHED}, format="json")

        self.assertEqual(blocked.status_code, 400)
        self.assertEqual(done.status_code, 200, done.data)


class ChangeTaskBlockTests(ChangeTaskBase, APITestCase):
    def block(self, task_id, blocker_id):
        return self.client.post(f"{LIST_URL}{task_id}/block/", {"blocked_by": blocker_id}, format="json")

    def test_a_task_can_be_blocked_by_another_and_it_shows(self):
        first = self.create_task(title="First")
        second = self.create_task(title="Second")

        response = self.block(second, first)

        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["is_blocked"])
        self.assertEqual([row["id"] for row in response.data["blocked_by"]], [first])
        listed = {row["id"]: row for row in self.client.get(LIST_URL).data}
        self.assertFalse(listed[first]["is_blocked"])
        self.assertTrue(listed[second]["is_blocked"])

    def test_bad_blocks_are_rejected(self):
        first = self.create_task(title="First")
        second = self.create_task(title="Second")
        self.block(second, first)

        for name, task_id, blocker_id in (
            ("itself", first, first),
            ("again", second, first),
            ("a loop", first, second),
            ("a task of another request for change", second, 1),
            ("a task that does not exist", second, 9999),
        ):
            with self.subTest(name):
                self.assertEqual(self.block(task_id, blocker_id).status_code, 400)
        self.assertEqual(ChangeTaskBlock.objects.filter(is_deleted=False).count(), 1)

    def test_a_blocked_task_cannot_start_until_the_blocker_is_done(self):
        first = self.create_task(title="First")
        second = self.create_task(title="Second")
        self.block(second, first)
        self.run_rfc()

        refused = self.client.post(f"{LIST_URL}{second}/status/", {"status": RequestForChangeStatus.STARTED}, format="json")
        for step in (RequestForChangeStatus.STARTED, RequestForChangeStatus.FINISHED):
            self.client.post(f"{LIST_URL}{first}/status/", {"status": step}, format="json")
        allowed = self.client.post(f"{LIST_URL}{second}/status/", {"status": RequestForChangeStatus.STARTED}, format="json")

        self.assertEqual(refused.status_code, 400)
        self.assertEqual(allowed.status_code, 200, allowed.data)

    def test_a_block_can_be_removed(self):
        first = self.create_task(title="First")
        second = self.create_task(title="Second")
        self.block(second, first)

        response = self.client.delete(f"{LIST_URL}{second}/block/{first}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(self.client.get(f"{LIST_URL}{second}/").data["is_blocked"])
        self.assertEqual(self.client.delete(f"{LIST_URL}{second}/block/{first}/").status_code, 404)

    def test_deleting_a_task_removes_the_blocks_it_was_part_of(self):
        first = self.create_task(title="First")
        second = self.create_task(title="Second")
        self.block(second, first)

        self.client.delete(f"{LIST_URL}{first}/")

        self.assertFalse(self.client.get(f"{LIST_URL}{second}/").data["is_blocked"])
        self.assertEqual(self.client.get(f"{LIST_URL}{second}/").data["blocked_by"], [])
