"""NotificationService called directly. Fixture: notification 1 (location all, runs to 2099), admin is user 1."""
from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework import status

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.misc.misc import Notification
from NearBeach.services.NotificationService import NotificationService


class NotificationServiceTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self):
        self.user = User.objects.get(username="admin")
        self.now = timezone.now()
        self.service = NotificationService(destination="notification", location_id=1)

    def request(self, data=None, query=None):
        return SimpleNamespace(data=data or {}, user=self.user, method="POST", query_params=query or {})

    def body(self, **overrides):
        return {
            "header": "Maintenance",
            "message": "Down tonight",
            "start_date": (self.now - timedelta(days=1)).isoformat(),
            "end_date": (self.now + timedelta(days=1)).isoformat(),
            "location": "login",
            **overrides,
        }

    def make(self, **overrides):
        fields = {
            "header": "Made",
            "message": "Made message",
            "start_date": self.now - timedelta(days=1),
            "end_date": self.now + timedelta(days=1),
            "location": "all",
            **overrides,
        }
        return Notification.objects.create(**fields)

    def test_create(self):
        data, http_status = self.service.create(self.request(self.body()))

        self.assertEqual(http_status, status.HTTP_201_CREATED)
        self.assertEqual((data["header"], data["location"]), ("Maintenance", "login"))
        created = Notification.objects.get(pk=data["id"])
        self.assertEqual((created.change_user, created.creation_user), (self.user, self.user))

    def test_create_rejects_bad_input_and_saves_nothing(self):
        before = Notification.objects.count()

        for name, body in {
            "empty": {},
            "no header": self.body(header=""),
            "long header": self.body(header="x" * 256),
            "no message": self.body(message=""),
            "bad location": self.body(location="nowhere"),
            "bad date": self.body(start_date="not a date"),
            "end before start": self.body(
                start_date=(self.now + timedelta(days=2)).isoformat(),
                end_date=self.now.isoformat(),
            ),
        }.items():
            with self.subTest(name):
                _, http_status = self.service.create(self.request(body))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(Notification.objects.count(), before)

    def test_update_changes_only_what_is_sent_and_adds_no_row(self):
        before = Notification.objects.count()

        data, http_status = self.service.update(self.request({"header": "Renamed"}), None)

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual(data["header"], "Renamed")
        self.assertEqual(Notification.objects.get(pk=1).message, "Please ignore - this is a fixture notification")
        self.assertEqual(Notification.objects.count(), before)

    def test_update_rejects_an_end_date_before_the_stored_start(self):
        _, http_status = self.service.update(self.request({"end_date": "2000-01-01T00:00:00Z"}), None)

        self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

    def test_delete_is_soft(self):
        _, http_status = self.service.delete(self.request(), None)

        self.assertEqual(http_status, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Notification.objects.get(pk=1).is_deleted)
        self.assertEqual(self.service.retrieve()[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service.delete(self.request(), None)[1], status.HTTP_404_NOT_FOUND)

    def test_unknown_id_is_404(self):
        service = NotificationService(destination="notification", location_id=9999)

        self.assertEqual(service.retrieve()[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(service.update(self.request({"header": "x"}), None)[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(service.delete(self.request(), None)[1], status.HTTP_404_NOT_FOUND)

    def test_list_searches_every_word_in_header_or_message_and_skips_deleted(self):
        self.make(header="Alpha release", message="coming soon")
        self.make(header="Beta", message="release of alpha")
        self.make(header="Gamma", message="unrelated")
        self.make(header="Alpha deleted", message="release", is_deleted=True)

        results = NotificationService(destination="notification", location_id=0).get_list(
            self.request(query={"search": "alpha release"})
        )

        self.assertEqual([n.header for n in results], ["Alpha release", "Beta"])

    def test_list_without_search_is_ordered_by_header(self):
        self.make(header="Zed")
        self.make(header="Abe")

        results = NotificationService(destination="notification", location_id=0).get_list(self.request())

        headers = [n.header for n in results]
        self.assertEqual(headers, sorted(headers))

    def test_get_active_respects_window_location_and_deleted(self):
        self.make(header="login only", location="login")
        self.make(header="dashboard only", location="dashboard")
        self.make(header="future", start_date=self.now + timedelta(days=1), end_date=self.now + timedelta(days=2))
        self.make(header="expired", start_date=self.now - timedelta(days=2), end_date=self.now - timedelta(days=1))
        self.make(header="deleted", is_deleted=True)

        dashboard = [n.header for n in NotificationService.get_active("dashboard")]
        login = [n.header for n in NotificationService.get_active("login")]

        self.assertCountEqual(dashboard, ["A simple notification for everyone", "dashboard only"])
        self.assertCountEqual(login, ["A simple notification for everyone", "login only"])

    def test_writes_are_audited(self):
        data, _ = self.service.create(self.request(self.body()))
        audit = AuditLog.objects.filter(object_type="notification", object_id=data["id"])
        self.assertEqual([a.action for a in audit], ["create"])

        service = NotificationService(destination="notification", location_id=data["id"])
        service.update(self.request({"header": "Changed"}), None)
        update = audit.get(action="update")
        self.assertEqual(list(update.changes), ["header"])

        # A no-op update writes nothing
        service.update(self.request({"header": "Changed"}), None)
        self.assertEqual(audit.filter(action="update").count(), 1)

        service.delete(self.request(), None)
        self.assertTrue(audit.filter(action="delete").exists())
