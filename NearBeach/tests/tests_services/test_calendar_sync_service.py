"""Planner -> calendar sync: the .ics builder, the push/retry service, the providers and the cron commands.

Fixture data: user admin (pk 1) has an email address; project 2 exists. Provider HTTP is always mocked.
CALENDAR_SYNC_ASYNC is False under `manage.py test`, so pushes run inline once the commit callbacks fire.
"""
import os
import tempfile
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from NearBeach.models.calendar_sync import CalendarConnection, CalendarSyncSetting, PlannerEventSync
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.models.project import Project
from NearBeach.services.PlannerEventService import PlannerEventService
from NearBeach.services.calendar_sync.CalendarSyncService import MAX_ATTEMPTS, CalendarSyncService
from NearBeach.services.calendar_sync.IcsBuilder import IcsBuilder, escape_text, fold
from NearBeach.services.calendar_sync.providers.base import CalendarAuthError, CalendarSyncError
from NearBeach.services.calendar_sync.providers.google import GoogleCalendarProvider
from NearBeach.services.calendar_sync.providers.microsoft import MicrosoftCalendarProvider
from NearBeach.utils.enums.calendar_sync_enums import CalendarSyncAction, CalendarSyncStatus

PROVIDER_SETTINGS = {
    "GOOGLE_CALENDAR_CLIENT_ID": "test-google-id",
    "GOOGLE_CALENDAR_CLIENT_SECRET": "test-google-secret",
    "MICROSOFT_CALENDAR_CLIENT_ID": "test-ms-id",
    "MICROSOFT_CALENDAR_CLIENT_SECRET": "test-ms-secret",
}


def fake_response(status_code, body=None):
    return SimpleNamespace(status_code=status_code, json=lambda: body if body is not None else {})


class IcsFormattingTests(SimpleTestCase):
    def test_text_is_escaped(self):
        self.assertEqual(escape_text("a;b,c\\d\ne"), "a\\;b\\,c\\\\d\\ne")

    def test_long_lines_are_folded_at_75_octets_without_splitting_characters(self):
        line = "SUMMARY:" + "日本語" * 40
        folded = fold(line)

        for piece in folded.split("\r\n"):
            self.assertLessEqual(len(piece.encode("utf-8")), 75)
        self.assertEqual(folded.replace("\r\n ", ""), line)


class CalendarSyncTestBase(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self):
        self.user = User.objects.get(username="admin")
        self.project = Project.objects.get(pk=2)

    def set_method(self, method):
        CalendarSyncSetting.objects.update_or_create(user=self.user, defaults={"method": method})

    def make_event(self, **overrides):
        start = timezone.now() + timedelta(days=1)
        values = {
            "title": "Focus time",
            "start_date": start,
            "end_date": start + timedelta(hours=1),
            "owner": self.user,
            "project": self.project,
        }
        values.update(overrides)
        return PlannerEvent.objects.create(**values)

    def request(self, data=None):
        return SimpleNamespace(data=data or {}, user=self.user, method="POST", META={})

    def planner_service(self, location_id=0):
        return PlannerEventService(destination="planner_event", location_id=location_id)

    def create_through_service(self):
        body = {
            "title": "Focus time",
            "start_date": (timezone.now() + timedelta(days=1)).isoformat(),
            "end_date": (timezone.now() + timedelta(days=1, hours=1)).isoformat(),
            "project": 2,
        }
        with self.captureOnCommitCallbacks(execute=True):
            data, status = self.planner_service().create(self.request(body))
        self.assertEqual(status, 201, data)
        return data


class IcsSyncTests(CalendarSyncTestBase):
    def setUp(self):
        super().setUp()
        self.set_method("ics")

    def test_creating_an_event_emails_an_ics_request_with_sequence_zero(self):
        self.create_through_service()

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])
        filename, content, mimetype = mail.outbox[0].attachments[0]
        self.assertEqual(filename, "invite.ics")
        self.assertIn("method=REQUEST", mimetype)
        self.assertIn("METHOD:REQUEST", content)
        self.assertIn("SEQUENCE:0", content)
        self.assertIn("SUMMARY:Focus time", content)
        self.assertEqual(PlannerEventSync.objects.get().status, CalendarSyncStatus.SYNCED)

    def test_update_keeps_the_uid_and_raises_the_sequence_then_delete_cancels(self):
        data = self.create_through_service()
        uid = PlannerEventSync.objects.get().ics_uid

        request = self.request({"title": "Renamed"})
        request.method = "PATCH"
        with self.captureOnCommitCallbacks(execute=True):
            self.planner_service(data["id"]).update(request)
        with self.captureOnCommitCallbacks(execute=True):
            self.planner_service(data["id"]).delete(self.request())

        self.assertEqual(len(mail.outbox), 3)
        update_ics = mail.outbox[1].attachments[0][1]
        cancel_ics = mail.outbox[2].attachments[0][1]
        self.assertIn(f"UID:{uid}@nearbeach", update_ics)
        self.assertIn("SEQUENCE:1", update_ics)
        self.assertIn("SUMMARY:Renamed", update_ics)
        self.assertIn(f"UID:{uid}@nearbeach", cancel_ics)
        self.assertIn("METHOD:CANCEL", cancel_ics)
        self.assertIn("STATUS:CANCELLED", cancel_ics)
        self.assertIn("SEQUENCE:2", cancel_ics)
        self.assertIn("remove it from your calendar", mail.outbox[2].body)
        self.assertIn("add it to your calendar", mail.outbox[0].body)

    def test_a_rolled_back_save_sends_nothing(self):
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            self.create_through_service_without_commit()
        self.assertEqual(len(callbacks), 1)
        self.assertEqual(mail.outbox, [])

    def create_through_service_without_commit(self):
        body = {
            "title": "Focus time",
            "start_date": (timezone.now() + timedelta(days=1)).isoformat(),
            "end_date": (timezone.now() + timedelta(days=1, hours=1)).isoformat(),
            "project": 2,
        }
        self.planner_service().create(self.request(body))

    def test_deleting_an_event_that_never_synced_sends_nothing(self):
        self.set_method("off")
        data = self.create_through_service()
        self.set_method("ics")

        with self.captureOnCommitCallbacks(execute=True):
            self.planner_service(data["id"]).delete(self.request())

        self.assertEqual(mail.outbox, [])

    def test_smtp_failure_is_retried_then_gives_up(self):
        event = self.make_event()
        with mock.patch(
            "NearBeach.services.calendar_sync.CalendarSyncService.AsyncEmailService.send_now",
            side_effect=OSError("smtp down"),
        ):
            (sync_id,) = CalendarSyncService.queue(event.pk)
            for _attempt in range(MAX_ATTEMPTS):
                CalendarSyncService.push(sync_id)

        sync = PlannerEventSync.objects.get(pk=sync_id)
        self.assertEqual(sync.status, CalendarSyncStatus.FAILED)
        self.assertEqual(sync.attempts, MAX_ATTEMPTS)

    def test_user_without_email_fails_without_retry(self):
        User.objects.filter(pk=self.user.pk).update(email="")
        event = self.make_event()

        (sync_id,) = CalendarSyncService.queue(event.pk)
        CalendarSyncService.push(sync_id)

        self.assertEqual(PlannerEventSync.objects.get(pk=sync_id).status, CalendarSyncStatus.FAILED)


class OffAndBackfillTests(CalendarSyncTestBase):
    def test_nothing_is_queued_when_sync_is_off(self):
        self.create_through_service()

        self.assertFalse(PlannerEventSync.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_backfill_queues_only_live_events_that_have_not_ended(self):
        future = self.make_event()
        ended = self.make_event(
            start_date=timezone.now() - timedelta(days=2), end_date=timezone.now() - timedelta(days=1)
        )
        deleted = self.make_event(is_deleted=True)
        self.set_method("ics")

        CalendarSyncService.backfill(self.user)

        self.assertEqual(list(PlannerEventSync.objects.values_list("event_id", flat=True)), [future.pk])
        self.assertNotIn(ended.pk, PlannerEventSync.objects.values_list("event_id", flat=True))
        self.assertNotIn(deleted.pk, PlannerEventSync.objects.values_list("event_id", flat=True))

    def test_forget_keeps_rows_but_stops_tracking_them(self):
        self.set_method("ics")
        CalendarSyncService.queue(self.make_event().pk)

        CalendarSyncService.forget(self.user)

        self.assertTrue(PlannerEventSync.objects.filter(is_deleted=True).exists())
        self.assertFalse(PlannerEventSync.objects.filter(is_deleted=False).exists())


@override_settings(**PROVIDER_SETTINGS)
class ProviderSyncTests(CalendarSyncTestBase):
    def setUp(self):
        super().setUp()
        self.set_method("google")
        self.connection = CalendarConnection.objects.create(
            user=self.user,
            provider="google",
            account_email="admin@example.com",
            access_token="live-access",
            refresh_token="live-refresh",
            expires_at=timezone.now() + timedelta(hours=1),
        )

    def test_tokens_are_encrypted_at_rest(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT refresh_token FROM NearBeach_calendarconnection WHERE id = %s", [self.connection.pk]
            )
            stored = cursor.fetchone()[0]

        self.assertNotIn("live-refresh", stored)
        self.assertEqual(CalendarConnection.objects.get(pk=self.connection.pk).refresh_token, "live-refresh")

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.request")
    def test_create_then_update_then_delete_call_the_google_api(self, request):
        event = self.make_event()
        request.return_value = fake_response(200, {"id": "g-123"})

        (sync_id,) = CalendarSyncService.queue(event.pk)
        CalendarSyncService.push(sync_id)
        self.assertEqual(PlannerEventSync.objects.get(pk=sync_id).external_id, "g-123")
        method, url = request.call_args.args[:2]
        self.assertEqual(method, "POST")
        self.assertTrue(url.endswith("/calendars/primary/events"))
        self.assertEqual(request.call_args.kwargs["headers"]["Authorization"], "Bearer live-access")

        CalendarSyncService.push(CalendarSyncService.queue(event.pk)[0])
        self.assertEqual(request.call_args.args[0], "PATCH")
        self.assertTrue(request.call_args.args[1].endswith("/events/g-123"))

        PlannerEvent.objects.filter(pk=event.pk).update(is_deleted=True)
        request.return_value = fake_response(204)
        CalendarSyncService.push(CalendarSyncService.queue(event.pk)[0])
        self.assertEqual(request.call_args.args[0], "DELETE")
        sync = PlannerEventSync.objects.get(pk=sync_id)
        self.assertEqual((sync.action, sync.status), (CalendarSyncAction.DELETE, CalendarSyncStatus.SYNCED))

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.request")
    def test_an_event_removed_from_the_calendar_is_created_again(self, request):
        event = self.make_event()
        PlannerEventSync.objects.create(
            event=event, target="google", external_id="gone", status=CalendarSyncStatus.SYNCED,
            last_synced_at=timezone.now(),
        )
        request.side_effect = [fake_response(404), fake_response(200, {"id": "new-id"})]

        CalendarSyncService.push(CalendarSyncService.queue(event.pk)[0])

        self.assertEqual(PlannerEventSync.objects.get(event=event).external_id, "new-id")

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.post")
    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.request")
    def test_an_expired_access_token_is_refreshed_first(self, request, post):
        CalendarConnection.objects.filter(pk=self.connection.pk).update(expires_at=timezone.now())
        post.return_value = fake_response(200, {"access_token": "fresh", "expires_in": 3600})
        request.return_value = fake_response(200, {"id": "g-1"})

        CalendarSyncService.push(CalendarSyncService.queue(self.make_event().pk)[0])

        self.assertEqual(post.call_args.kwargs["data"]["grant_type"], "refresh_token")
        self.assertEqual(request.call_args.kwargs["headers"]["Authorization"], "Bearer fresh")
        self.assertEqual(CalendarConnection.objects.get(pk=self.connection.pk).access_token, "fresh")

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.post")
    def test_a_refused_refresh_token_asks_the_user_to_reconnect(self, post):
        CalendarConnection.objects.filter(pk=self.connection.pk).update(expires_at=timezone.now())
        post.return_value = fake_response(400, {"error": "invalid_grant"})

        sync_id = CalendarSyncService.queue(self.make_event().pk)[0]
        CalendarSyncService.push(sync_id)

        self.assertEqual(PlannerEventSync.objects.get(pk=sync_id).status, CalendarSyncStatus.FAILED)
        self.assertTrue(CalendarConnection.objects.get(pk=self.connection.pk).needs_reconnect)

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.request")
    def test_a_server_error_stays_pending_for_the_retry_command(self, request):
        request.return_value = fake_response(503)

        sync_id = CalendarSyncService.queue(self.make_event().pk)[0]
        CalendarSyncService.push(sync_id)

        sync = PlannerEventSync.objects.get(pk=sync_id)
        self.assertEqual((sync.status, sync.attempts), (CalendarSyncStatus.PENDING, 1))
        self.assertEqual(CalendarSyncService.due_for_retry(), [])  # backing off

        PlannerEventSync.objects.filter(pk=sync_id).update(last_attempt_at=timezone.now() - timedelta(minutes=5))
        request.return_value = fake_response(200, {"id": "g-9"})
        call_command("runcalendarsync", stdout=open(os.devnull, "w"))

        self.assertEqual(PlannerEventSync.objects.get(pk=sync_id).status, CalendarSyncStatus.SYNCED)

    def test_no_connection_fails_without_retry(self):
        CalendarConnection.objects.filter(pk=self.connection.pk).update(is_deleted=True)

        sync_id = CalendarSyncService.queue(self.make_event().pk)[0]
        CalendarSyncService.push(sync_id)

        self.assertEqual(PlannerEventSync.objects.get(pk=sync_id).status, CalendarSyncStatus.FAILED)


@override_settings(**PROVIDER_SETTINGS)
class ProviderClientTests(CalendarSyncTestBase):
    def test_google_consent_url_asks_for_offline_access_with_pkce(self):
        url = GoogleCalendarProvider().authorisation_url("https://nb.test/cb", "state-1", "challenge-1")

        self.assertIn("access_type=offline", url)
        self.assertIn("prompt=consent", url)
        self.assertIn("code_challenge=challenge-1", url)
        self.assertIn("calendar.events", url)

    @override_settings(MICROSOFT_CALENDAR_TENANT="contoso")
    def test_microsoft_uses_the_configured_tenant(self):
        url = MicrosoftCalendarProvider().authorisation_url("https://nb.test/cb", "s", "c")

        self.assertTrue(url.startswith("https://login.microsoftonline.com/contoso/oauth2/v2.0/authorize?"))
        self.assertIn("offline_access", url)

    def test_microsoft_payload_uses_utc_local_times(self):
        event = self.make_event()

        payload = MicrosoftCalendarProvider.payload(event)

        self.assertEqual(payload["start"]["timeZone"], "UTC")
        self.assertNotIn("+", payload["start"]["dateTime"])

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.post")
    def test_a_code_exchange_without_a_refresh_token_is_refused(self, post):
        post.return_value = fake_response(200, {"access_token": "a", "expires_in": 3600})

        with self.assertRaises(CalendarAuthError):
            GoogleCalendarProvider().exchange_code("code", "https://nb.test/cb", "verifier")

    @mock.patch("NearBeach.services.calendar_sync.providers.base.requests.post")
    def test_a_token_endpoint_outage_can_be_retried(self, post):
        post.return_value = fake_response(502)

        with self.assertRaises(CalendarSyncError) as raised:
            GoogleCalendarProvider().exchange_code("code", "https://nb.test/cb", "verifier")
        self.assertNotIsInstance(raised.exception, CalendarAuthError)

    @override_settings(GOOGLE_CALENDAR_CLIENT_SECRET="")
    def test_a_provider_without_a_secret_is_not_configured(self):
        self.assertFalse(GoogleCalendarProvider().is_configured())
        self.assertTrue(MicrosoftCalendarProvider().is_configured())

    def test_ics_builder_includes_the_object_link_when_site_url_is_set(self):
        event = self.make_event()
        sync = PlannerEventSync(event=event, target="ics")

        with self.settings(SITE_URL="https://nb.test/"):
            ics = IcsBuilder(event, sync).build()

        self.assertIn("URL:https://nb.test/project/2", ics)
        self.assertTrue(ics.endswith("END:VCALENDAR\r\n"))


class UpdateCrontabTests(SimpleTestCase):
    def test_both_jobs_are_written_once_and_replaced_in_place(self):
        with tempfile.NamedTemporaryFile("w+", suffix=".cron", delete=False) as handle:
            handle.write("0 1 * * * python3 /old/manage.py runscheduler 2>&1\n")
            path = handle.name
        self.addCleanup(os.remove, path)

        with self.settings(CRONTAB_PATH=path, BASE_DIR="/srv/nb"):
            call_command("updatecrontab")
            call_command("updatecrontab")

        with open(path) as crontab:
            lines = crontab.read().splitlines()
        self.assertIn("0 0 * * * python3 /srv/nb/manage.py runscheduler 2>&1", lines)
        self.assertIn("*/15 * * * * python3 /srv/nb/manage.py runcalendarsync 2>&1", lines)
        self.assertEqual(len([line for line in lines if "runcalendarsync" in line]), 1)
