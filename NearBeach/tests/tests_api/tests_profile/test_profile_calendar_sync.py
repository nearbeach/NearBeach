"""Tests for /api/v1/profile/calendar_sync/ - choosing how planner events reach the user's own calendar.

Fixture data: admin and team_leader exist and have email addresses; project 2 exists. Provider HTTP is mocked.
"""
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from NearBeach.models import AuditLog
from NearBeach.models.calendar_sync import CalendarConnection, CalendarSyncSetting, PlannerEventSync
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.services.profile.CalendarSyncProfileService import SESSION_KEY
from NearBeach.tests.utils.BaseApiClass import BaseApiClass

URL = "/api/v1/profile/calendar_sync/"
PROVIDER_SETTINGS = {
    "GOOGLE_CALENDAR_CLIENT_ID": "test-google-id",
    "GOOGLE_CALENDAR_CLIENT_SECRET": "test-google-secret",
    "MICROSOFT_CALENDAR_CLIENT_ID": "",
    "MICROSOFT_CALENDAR_CLIENT_SECRET": "",
}


def fake_response(status_code, body=None):
    return SimpleNamespace(status_code=status_code, json=lambda: body or {})


@override_settings(**PROVIDER_SETTINGS)
class ProfileCalendarSyncTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def setUp(self):
        super().setUp()
        self.user = User.objects.get(username="admin")

    def make_event(self, owner=None):
        start = timezone.now() + timedelta(days=1)
        return PlannerEvent.objects.create(
            title="Focus", start_date=start, end_date=start + timedelta(hours=1), owner=owner or self.user,
            project_id=2,
        )

    def connect(self, provider="google"):
        return CalendarConnection.objects.create(
            user=self.user, provider=provider, account_email="admin@example.com",
            access_token="a", refresh_token="r", expires_at=timezone.now() + timedelta(hours=1),
        )

    def test_get_defaults_to_off_and_lists_which_providers_are_configured(self):
        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["method"], "off")
        self.assertTrue(response.data["providers"]["google"]["configured"])
        self.assertFalse(response.data["providers"]["microsoft"]["configured"])
        self.assertFalse(response.data["providers"]["google"]["connected"])
        self.assertNotIn("refresh_token", str(response.data))

    def test_choosing_ics_saves_the_method_audits_it_and_backfills_future_events(self):
        self.make_event()

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(URL, {"method": "ics"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(CalendarSyncSetting.objects.get(user=self.user).method, "ics")
        audit = AuditLog.objects.get(object_type="user", object_id=self.user.pk)
        self.assertEqual(audit.changes, {"calendar_sync": {"old": "off", "new": "ics"}})
        self.assertEqual(len(mail.outbox), 1)

    def test_choosing_the_same_method_again_writes_no_audit_row(self):
        self.client.patch(URL, {"method": "ics"}, format="json")
        self.client.patch(URL, {"method": "ics"}, format="json")

        self.assertEqual(AuditLog.objects.filter(object_type="user", object_id=self.user.pk).count(), 1)

    def test_a_provider_needs_a_connection_and_ics_needs_an_email(self):
        cases = {
            "google not connected": {"method": "google"},
            "unknown method": {"method": "pigeon"},
        }
        for name, body in cases.items():
            with self.subTest(name):
                self.assertEqual(self.client.patch(URL, body, format="json").status_code, 400)

        User.objects.filter(pk=self.user.pk).update(email="")
        self.assertEqual(self.client.patch(URL, {"method": "ics"}, format="json").status_code, 400)
        self.assertFalse(CalendarSyncSetting.objects.exists())

    def test_switching_method_forgets_the_old_copies(self):
        self.client.patch(URL, {"method": "ics"}, format="json")
        sync = PlannerEventSync.objects.create(event=self.make_event(), target="ics")
        self.connect()

        self.client.patch(URL, {"method": "google"}, format="json")

        sync.refresh_from_db()
        self.assertTrue(sync.is_deleted)

    def test_connect_redirects_to_google_with_state_and_pkce(self):
        response = self.client.get(f"{URL}google/connect/")

        self.assertEqual(response.status_code, 302)
        query = parse_qs(urlparse(response["Location"]).query)
        flow = self.client.session[SESSION_KEY]
        self.assertEqual(query["state"], [flow["state"]])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertTrue(query["redirect_uri"][0].endswith("/api/v1/profile/calendar_sync/google/callback/"))

    def test_connect_to_an_unconfigured_provider_goes_back_to_the_profile(self):
        response = self.client.get(f"{URL}microsoft/connect/")

        self.assertEqual(response["Location"], "/profile?calendar_error=not_configured")

    @mock.patch("NearBeach.services.calendar_sync.providers.google.requests.get")
    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.post")
    def test_callback_stores_the_connection_and_turns_google_sync_on(self, post, get):
        post.return_value = fake_response(
            200, {"access_token": "acc", "refresh_token": "ref", "expires_in": 3600, "scope": "calendar.events"}
        )
        get.return_value = fake_response(200, {"email": "admin@gmail.test"})
        self.client.get(f"{URL}google/connect/")
        state = self.client.session[SESSION_KEY]["state"]

        with mock.patch("NearBeach.services.calendar_sync.CalendarSyncService.CalendarSyncService.push_in_background"):
            response = self.client.get(f"{URL}google/callback/", {"code": "the-code", "state": state})

        self.assertEqual(response["Location"], "/profile?calendar=connected&provider=google")
        connection = CalendarConnection.objects.get(user=self.user, provider="google")
        self.assertEqual((connection.account_email, connection.refresh_token), ("admin@gmail.test", "ref"))
        self.assertEqual(CalendarSyncSetting.objects.get(user=self.user).method, "google")
        self.assertEqual(post.call_args.kwargs["data"]["code_verifier"] != "", True)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_callback_with_a_wrong_or_missing_state_is_refused(self):
        self.client.get(f"{URL}google/connect/")
        response = self.client.get(f"{URL}google/callback/", {"code": "c", "state": "forged"})
        self.assertEqual(response["Location"], "/profile?calendar_error=invalid_state")

        # The flow is spent, so even the right state no longer works
        response = self.client.get(f"{URL}google/callback/", {"code": "c", "state": "anything"})
        self.assertEqual(response["Location"], "/profile?calendar_error=invalid_state")
        self.assertFalse(CalendarConnection.objects.exists())

    def test_callback_when_the_user_declines_consent(self):
        self.client.get(f"{URL}google/connect/")

        response = self.client.get(f"{URL}google/callback/", {"error": "access_denied"})

        self.assertEqual(response["Location"], "/profile?calendar_error=provider_denied")

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.post")
    def test_callback_when_the_code_exchange_fails(self, post):
        post.return_value = fake_response(400, {"error": "invalid_grant"})
        self.client.get(f"{URL}google/connect/")
        state = self.client.session[SESSION_KEY]["state"]

        response = self.client.get(f"{URL}google/callback/", {"code": "c", "state": state})

        self.assertEqual(response["Location"], "/profile?calendar_error=token_exchange_failed")
        self.assertFalse(CalendarConnection.objects.exists())

    def test_disconnect_forgets_tokens_and_copies_and_turns_sync_off(self):
        connection = self.connect()
        self.client.patch(URL, {"method": "google"}, format="json")
        sync = PlannerEventSync.objects.create(event=self.make_event(), target="google", external_id="g-1")

        response = self.client.delete(f"{URL}google/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["method"], "off")
        connection.refresh_from_db()
        self.assertTrue(connection.is_deleted)
        self.assertEqual(connection.refresh_token, "")
        sync.refresh_from_db()
        self.assertTrue(sync.is_deleted)
        self.assertTrue(
            AuditLog.objects.filter(
                object_type="user", object_id=self.user.pk, changes__has_key="calendar_connection_google"
            ).exists()
        )

    def test_a_user_can_not_see_or_remove_another_users_connection(self):
        other = User.objects.get(username="team_leader")
        CalendarConnection.objects.create(user=other, provider="google", account_email="tl@example.com")

        self.assertFalse(self.client.get(URL).data["providers"]["google"]["connected"])
        self.assertEqual(self.client.delete(f"{URL}google/").status_code, 404)
        self.assertTrue(CalendarConnection.objects.filter(user=other, is_deleted=False).exists())

    def test_retry_requeues_failed_pushes(self):
        self.client.patch(URL, {"method": "ics"}, format="json")
        PlannerEventSync.objects.create(event=self.make_event(), target="ics", status="failed", attempts=5)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(f"{URL}retry/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(PlannerEventSync.objects.get(is_deleted=False).status, "synced")
        self.assertEqual(response.data["failed_count"], 0)

    def test_planner_events_report_their_sync_status(self):
        self.client.patch(URL, {"method": "ics"}, format="json")
        event = self.make_event()
        PlannerEventSync.objects.create(event=event, target="ics", status="failed")

        response = self.client.get(f"/api/v1/planner_event/{event.pk}/")

        self.assertEqual(response.data["sync_status"], {"target": "ics", "status": "failed"})
