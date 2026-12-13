"""DiagnosticService called directly. Fixture: admin (user 1, a superuser) has an email address; no_group (user 6) too.

The file storage is always a LocalFileHandler in a temporary folder, or a stand-in - these tests never write to the
real private media folder and never touch S3 or Azure.
"""
import json
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.http import Http404
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework import status

from NearBeach.models.document.document import Document
from NearBeach.services.administration.DiagnosticService import DiagnosticService
from NearBeach.services.document.file_handler.LocalFileHandler import LocalFileHandler

SERVICE = "NearBeach.services.administration.DiagnosticService"
SECRET = "super-secret-value-0123456789"


class ConfigurationTests(SimpleTestCase):
    def report(self, **overrides):
        with override_settings(**overrides):
            data, http_status = DiagnosticService.get_configuration()
        self.assertEqual(http_status, status.HTTP_200_OK)
        return data

    def test_secrets_are_never_returned_only_whether_they_are_filled_in(self):
        data = self.report(
            AWS_ACCESS_KEY_ID=SECRET, AWS_SECRET_ACCESS_KEY=SECRET, AWS_STORAGE_BUCKET_NAME=SECRET,
            AWS_S3_ENDPOINT_URL=SECRET, AZURE_STORAGE_CONNECTION_STRING=SECRET, AZURE_STORAGE_CONTAINER_NAME=SECRET,
            EMAIL_HOST_PASSWORD=SECRET, EMAIL_HOST_USER=SECRET, EMAIL_HOST=SECRET, DEFAULT_FROM_EMAIL=SECRET,
        )

        self.assertNotIn(SECRET, json.dumps(data))
        self.assertTrue(all(data["storage"]["s3"].values()))
        self.assertTrue(all(data["storage"]["azure"].values()))
        self.assertTrue(data["email"]["settings"]["EMAIL_HOST_PASSWORD"])

    def test_empty_and_missing_settings_are_not_filled_in(self):
        data = self.report(AWS_ACCESS_KEY_ID="", AWS_SECRET_ACCESS_KEY=None, EMAIL_HOST="", EMAIL_HOST_USER=None)

        self.assertFalse(data["storage"]["s3"]["AWS_ACCESS_KEY_ID"])
        self.assertFalse(data["storage"]["s3"]["AWS_SECRET_ACCESS_KEY"])
        self.assertFalse(data["email"]["settings"]["EMAIL_HOST"])
        self.assertFalse(data["email"]["settings"]["EMAIL_HOST_USER"])

    def test_the_active_storage_is_named(self):
        self.assertEqual(self.report(AWS_ACCESS_KEY_ID="", AZURE_STORAGE_CONNECTION_STRING="")["storage"]["active"], "local")
        self.assertEqual(self.report(AWS_ACCESS_KEY_ID="k")["storage"]["active"], "s3")
        self.assertEqual(
            self.report(AWS_ACCESS_KEY_ID="", AZURE_STORAGE_CONNECTION_STRING="c")["storage"]["active"], "azure"
        )

    def test_hosts_and_origins_are_listed(self):
        data = self.report(ALLOWED_HOSTS=["a.example", "b.example"], CSRF_TRUSTED_ORIGINS=["https://a.example"])

        self.assertEqual(data["hosts"]["allowed_hosts"], ["a.example", "b.example"])
        self.assertEqual(data["hosts"]["csrf_trusted_origins"], ["https://a.example"])

    def test_no_trusted_origins_is_an_empty_list(self):
        with override_settings():
            from django.conf import settings
            del settings.CSRF_TRUSTED_ORIGINS
            data, _ = DiagnosticService.get_configuration()

        self.assertEqual(data["hosts"]["csrf_trusted_origins"], [])

    def test_the_email_backend_and_debug_are_reported(self):
        data = self.report(EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend", DEBUG=True)

        self.assertEqual(data["email"]["backend"], "django.core.mail.backends.smtp.EmailBackend")
        self.assertIs(data["debug"], True)


class EmailTestTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    @staticmethod
    def request(username="admin"):
        return SimpleNamespace(user=User.objects.get(username=username))

    def test_sends_one_email_to_the_users_own_address(self):
        user = User.objects.get(username="admin")

        data, http_status = DiagnosticService.send_test_email(self.request())

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual(data, {"detail": user.email})
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [user.email])

    def test_a_user_without_an_email_address_gets_a_400_and_nothing_is_sent(self):
        User.objects.filter(username="admin").update(email="")

        data, http_status = DiagnosticService.send_test_email(self.request())

        self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)
        self.assertIn("no email address", data["detail"])
        self.assertEqual(mail.outbox, [])

    def test_a_mail_server_failure_is_a_502_that_says_why(self):
        with mock.patch(f"{SERVICE}.send_mail", side_effect=OSError("Connection refused")):
            data, http_status = DiagnosticService.send_test_email(self.request())

        self.assertEqual(http_status, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("Connection refused", data["detail"])


class UploadTestTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.handler = LocalFileHandler(SimpleNamespace(PRIVATE_MEDIA_ROOT=self.folder))
        self.request = SimpleNamespace(user=User.objects.get(username="admin"))

    def run_test(self, handler=None):
        with mock.patch(f"{SERVICE}.FILE_HANDLER", handler or self.handler):
            return DiagnosticService.run_upload_test(self.request)

    @staticmethod
    def steps(data):
        return {step["name"]: step for step in data["steps"]}

    def test_a_working_storage_passes_every_step(self):
        data, http_status = self.run_test()

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertTrue(data["ok"])
        self.assertEqual([step["name"] for step in data["steps"]], ["upload", "download", "compare", "clean_up"])
        self.assertTrue(all(step["ok"] for step in data["steps"]))

    def test_it_leaves_nothing_behind(self):
        before = Document.objects.count()

        self.run_test()

        self.assertEqual(Document.objects.count(), before)
        self.assertEqual(list(Path(self.folder).rglob("*.txt")), [])

    def test_each_run_uses_a_new_file(self):
        stored = []
        original = self.handler.upload

        def spy(upload, document, file):
            original(upload, document, file)
            stored.append(document.document.name)

        self.handler.upload = spy
        self.run_test()
        self.run_test()

        self.assertEqual(len(set(stored)), 2)

    def test_a_failing_upload_stops_there_says_why_and_still_cleans_up(self):
        handler = mock.Mock(spec=LocalFileHandler)
        handler.upload.side_effect = PermissionError("Access Denied for bucket")

        data, http_status = self.run_test(handler)

        steps = self.steps(data)
        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertFalse(data["ok"])
        self.assertEqual((steps["upload"]["ok"], steps["upload"]["detail"]), (False, "Access Denied for bucket"))
        self.assertNotIn("download", steps)
        self.assertTrue(steps["clean_up"]["ok"])
        self.assertFalse(Document.objects.filter(description="NearBeach diagnostic upload test").exists())

    def test_a_missing_file_fails_the_download(self):
        handler = mock.Mock(spec=LocalFileHandler)
        handler.fetch.side_effect = Http404()

        data, _ = self.run_test(handler)

        steps = self.steps(data)
        self.assertTrue(steps["upload"]["ok"])
        self.assertFalse(steps["download"]["ok"])
        self.assertNotIn("compare", steps)
        self.assertFalse(data["ok"])

    def test_a_different_file_coming_back_fails_the_comparison(self):
        handler = mock.Mock(spec=LocalFileHandler)
        handler.fetch.return_value = SimpleNamespace(streaming_content=iter([b"something else"]))

        data, _ = self.run_test(handler)

        steps = self.steps(data)
        self.assertTrue(steps["download"]["ok"])
        self.assertFalse(steps["compare"]["ok"])
        self.assertIn("not the file that went in", steps["compare"]["detail"])
        self.assertFalse(data["ok"])

    def test_a_failing_clean_up_is_reported_and_the_row_still_goes(self):
        handler = mock.Mock(spec=LocalFileHandler, wraps=self.handler)
        handler.delete.side_effect = OSError("Could not delete")

        data, _ = self.run_test(handler)

        steps = self.steps(data)
        self.assertTrue(steps["compare"]["ok"])
        self.assertEqual((steps["clean_up"]["ok"], steps["clean_up"]["detail"]), (False, "Could not delete"))
        self.assertFalse(data["ok"])
        self.assertFalse(Document.objects.filter(description="NearBeach diagnostic upload test").exists())
