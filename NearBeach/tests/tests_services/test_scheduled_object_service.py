"""Scheduled object service + run service. Fixture ids: groups 1 (Administration) and 2 (QA Team), organisation 1,
user `admin` is in both groups, `team_leader` only in group 2. Task/project statuses 1 and 2 exist."""
import datetime
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.misc.misc import ObjectTemplateGroup, ScheduledObject
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.project import Project
from NearBeach.models.task import Task
from NearBeach.services.ScheduledObjectRunService import ScheduledObjectRunService
from NearBeach.services.ScheduledObjectService import ScheduledObjectService


def body(**changes):
    data = {
        "title": "Weekly report",
        "description": "Write it",
        "object_type": "task",
        "organisation": 1,
        "object_start_date": "2026-01-01T09:30:00Z",
        "object_end_date": "2026-01-01T11:30:00Z",
        "frequency": "Weekly",
        "frequency_attribute": {"day_of_the_week": "monday"},
        "start_date": "2026-01-01",
        "group_list": [2],
    }
    data.update(changes)
    return data


class ServiceBase:
    fixtures = ["NearBeach_basic_setup.json"]

    @staticmethod
    def setUp():
        # The fixture ships scheduled objects of its own - these tests count rows, so start clean
        ScheduledObject.objects.all().delete()

    @staticmethod
    def request(data=None, username="admin"):
        return SimpleNamespace(
            data=data or {}, user=User.objects.get(username=username), method="POST", META={}, query_params={},
        )

    @staticmethod
    def service(pk=0):
        return ScheduledObjectService(destination="scheduled_object", location_id=pk)

    def create(self, **changes):
        data, code = self.service().create(self.request(body(**changes)))
        self.assertEqual(code, 201, data)
        return data


class ScheduledObjectServiceTests(ServiceBase, TestCase):
    def test_create_saves_schedule_template_groups_and_audit(self):
        data = self.create()
        scheduled = ScheduledObject.objects.get(pk=data["id"])
        self.assertEqual(scheduled.object_template.json["organisation"], 1)
        self.assertEqual(data["group_list"], [2])
        self.assertEqual(data["object_type"], "task")
        audit = AuditLog.objects.get(object_type="scheduled_object", object_id=scheduled.pk)
        self.assertEqual(audit.action, "create")

    def test_invalid_input_is_rejected_and_nothing_saved(self):
        cases = {
            "bad frequency": {"frequency": "Sometimes"},
            "missing day": {"frequency_attribute": {}},
            "kanban without setup": {"object_type": "kanban_card"},
            "bad type": {"object_type": "epic"},
            "end before start": {"end_date": "2025-01-01"},
            "no groups": {"group_list": []},
            "group user is not in": {"group_list": [3]},
        }
        for name, changes in cases.items():
            with self.subTest(name):
                _, code = self.service().create(self.request(body(**changes), username="team_leader"))
                self.assertEqual(code, 400)
        self.assertEqual(ScheduledObject.objects.count(), 0)

    def test_update_changes_fields_without_new_row_and_logs_only_changes(self):
        pk = self.create()["id"]
        data, code = self.service(pk).update(self.request({"title": "Renamed", "group_list": [1, 2],
                                                           "description": "New"}))
        self.assertEqual(code, 200)
        self.assertEqual(ScheduledObject.objects.count(), 1)
        self.assertEqual(data["description"], "New")
        self.assertEqual(sorted(data["group_list"]), [1, 2])
        audit = AuditLog.objects.filter(object_type="scheduled_object", object_id=pk, action="update").get()
        self.assertEqual(list(audit.changes), ["title"])

    def test_noop_update_writes_no_audit_row(self):
        pk = self.create()["id"]
        self.service(pk).update(self.request({"title": "Weekly report"}))
        self.assertFalse(AuditLog.objects.filter(object_id=pk, action="update", object_type="scheduled_object").exists())

    def test_update_can_remove_a_group(self):
        pk = self.create(group_list=[1, 2])["id"]
        data, _ = self.service(pk).update(self.request({"group_list": [2]}))
        self.assertEqual(data["group_list"], [2])
        self.assertEqual(ObjectTemplateGroup.objects.filter(is_deleted=True).count(), 1)

    def test_update_validates_against_stored_values(self):
        pk = self.create()["id"]
        _, code = self.service(pk).update(self.request({"end_date": "2025-12-31"}))
        self.assertEqual(code, 400)

    def test_delete_is_soft_and_second_delete_is_404(self):
        pk = self.create()["id"]
        self.assertEqual(self.service(pk).delete(self.request())[1], 204)
        self.assertTrue(ScheduledObject.objects.get(pk=pk).is_deleted)
        self.assertEqual(self.service(pk).delete(self.request())[1], 404)
        self.assertEqual(self.service(pk).retrieve(self.request())[1], 404)
        self.assertEqual(self.service(pk).update(self.request({"title": "x"}))[1], 404)
        self.assertTrue(AuditLog.objects.filter(object_id=pk, action="delete").exists())

    def test_list_filters_by_group_search_and_deleted(self):
        mine = self.create(title="Alpha", group_list=[2])["id"]
        self.create(title="Beta", group_list=[1])
        deleted = self.create(title="Alpha gone", group_list=[2])["id"]
        self.service(deleted).delete(self.request())

        def ids(username, **query):
            request = self.request(username=username)
            request.query_params = query
            return list(self.service().get_object_list(request).values_list("id", flat=True))

        self.assertEqual(ids("team_leader"), [mine])
        self.assertEqual(len(ids("admin")), 2)
        self.assertEqual(ids("admin", search="Alph"), [mine])
        self.assertEqual(ids("no_group"), [])


class ScheduledObjectRunServiceTests(ServiceBase, TestCase):
    monday = datetime.date(2026, 1, 5)

    def test_creates_task_with_groups_dates_and_audit_then_not_again(self):
        pk = self.create()["id"]
        result = ScheduledObjectRunService.run(self.monday)
        self.assertEqual(result, {"created": 1, "failed": 0})

        task = Task.objects.get(title="Weekly report")
        self.assertEqual(task.organisation_id, 1)
        self.assertEqual(task.end_date - task.start_date, datetime.timedelta(hours=2))
        self.assertTrue(ObjectAssignment.objects.filter(task=task, group_id=2).exists())
        self.assertTrue(AuditLog.objects.filter(object_type="task", object_id=task.pk, action="create").exists())

        scheduled = ScheduledObject.objects.get(pk=pk)
        self.assertEqual((scheduled.last_run, scheduled.run_count), (self.monday, 1))
        self.assertEqual(ScheduledObjectRunService.run(self.monday), {"created": 0, "failed": 0})

    def test_creates_project(self):
        self.create(object_type="project")
        ScheduledObjectRunService.run(self.monday)
        project = Project.objects.get(title="Weekly report")
        self.assertTrue(ObjectAssignment.objects.filter(project=project, group_id=2).exists())

    def test_creates_kanban_card_and_dates_a_duplicate_title(self):
        setup = {"kanban_board": 1, "kanban_column": 1, "kanban_level": 1}
        self.create(object_type="kanban_card", kanban_card_setup=setup)
        ScheduledObjectRunService.run(self.monday)
        ScheduledObjectRunService.run(self.monday + datetime.timedelta(days=7))
        titles = list(KanbanCard.objects.filter(title__startswith="Weekly report").order_by("sort_number")
                      .values_list("title", flat=True))
        self.assertEqual(titles, ["Weekly report", "Weekly report 2026-01-12"])

    def test_kanban_setup_must_match_board(self):
        data, code = self.service().create(self.request(body(
            object_type="kanban_card",
            kanban_card_setup={"kanban_board": 2, "kanban_column": 1, "kanban_level": 1},
        )))
        self.assertEqual(code, 400)

    def test_skipped_when_not_due_inactive_out_of_window_or_repeats_used(self):
        cases = {
            "wrong day": (self.monday + datetime.timedelta(days=1), {}),
            "inactive": (self.monday, {"is_active": False}),
            "not started": (self.monday, {"start_date": "2026-02-01"}),
            "ended": (self.monday, {"end_date": "2026-01-02"}),
        }
        for name, (today, changes) in cases.items():
            with self.subTest(name):
                ScheduledObject.objects.all().delete()
                self.create(**changes)
                self.assertEqual(ScheduledObjectRunService.run(today)["created"], 0)

    def test_number_of_repeats_is_respected(self):
        self.create(number_of_repeats=1)
        self.assertEqual(ScheduledObjectRunService.run(self.monday)["created"], 1)
        self.assertEqual(ScheduledObjectRunService.run(self.monday + datetime.timedelta(days=7))["created"], 0)
        self.assertEqual(Task.objects.filter(title="Weekly report").count(), 1)

    def test_one_failure_does_not_stop_the_rest(self):
        bad = self.create(title="Bad")["id"]
        self.create(title="Good")
        ScheduledObject.objects.filter(pk=bad).update(frequency_attribute={"day_of_the_week": "monday"})
        # Break the bad one: point its template at a type with no status rows
        scheduled = ScheduledObject.objects.get(pk=bad)
        scheduled.object_template.type = 2  # kanban card with no setup
        scheduled.object_template.save()
        result = ScheduledObjectRunService.run(self.monday)
        self.assertEqual(result, {"created": 1, "failed": 1})
        self.assertTrue(Task.objects.filter(title="Good").exists())
        self.assertEqual(ScheduledObject.objects.get(pk=bad).run_count, 0)
