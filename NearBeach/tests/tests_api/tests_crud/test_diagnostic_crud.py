"""Diagnostic endpoints - behaviour. admin (a superuser) has an email address in the fixture.

The file storage is a LocalFileHandler in a temporary folder - nothing is written to the real private media folder.
"""
import shutil
import tempfile
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.test import override_settings

from NearBeach.models.document.document import Document
from NearBeach.services.document.file_handler.LocalFileHandler import LocalFileHandler
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

ROOT = "/api/v1/administration/diagnostic"
SECRET = "super-secret-value-0123456789"


class DiagnosticApiTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def setUp(self):
        super().setUp()
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        patcher = mock.patch(
            "NearBeach.services.administration.DiagnosticService.FILE_HANDLER",
            LocalFileHandler(SimpleNamespace(PRIVATE_MEDIA_ROOT=folder)),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_report_has_every_section(self):
        response = self.client.get(f"{ROOT}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {"storage", "email", "hosts", "debug"})
        self.assertEqual(set(response.data["storage"]), {"active", "s3", "azure"})
        self.assertIn(response.data["storage"]["active"], ("local", "s3", "azure"))

    @override_settings(
        AWS_SECRET_ACCESS_KEY=SECRET, AZURE_STORAGE_CONNECTION_STRING=SECRET, EMAIL_HOST_PASSWORD=SECRET,
    )
    def test_the_report_never_contains_a_secret(self):
        response = self.client.get(f"{ROOT}/")

        self.assertNotIn(SECRET, response.content.decode())
        self.assertTrue(response.data["storage"]["s3"]["AWS_SECRET_ACCESS_KEY"])
        self.assertTrue(response.data["email"]["settings"]["EMAIL_HOST_PASSWORD"])

    def test_the_email_test_sends_to_the_signed_in_users_address(self):
        response = self.client.post(f"{ROOT}/email_test/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [User.objects.get(username="admin").email])
        self.assertEqual(response.data["detail"], mail.outbox[0].to[0])

    def test_the_email_test_needs_an_email_address(self):
        User.objects.filter(username="admin").update(email="")

        response = self.client.post(f"{ROOT}/email_test/")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(mail.outbox, [])

    def test_a_broken_mail_server_is_a_502_with_the_reason(self):
        with mock.patch("NearBeach.services.administration.DiagnosticService.send_mail", side_effect=OSError("No route to host")):
            response = self.client.post(f"{ROOT}/email_test/")

        self.assertEqual(response.status_code, 502)
        self.assertIn("No route to host", response.data["detail"])

    def test_the_upload_test_passes_and_leaves_nothing_behind(self):
        before = Document.objects.count()

        response = self.client.post(f"{ROOT}/upload_test/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["ok"])
        self.assertEqual([step["name"] for step in response.data["steps"]], ["upload", "download", "compare", "clean_up"])
        self.assertEqual(Document.objects.count(), before)

    def test_a_broken_storage_is_still_a_200_that_says_which_step_failed(self):
        handler = mock.Mock(spec=LocalFileHandler)
        handler.upload.side_effect = PermissionError("Access Denied")
        with mock.patch("NearBeach.services.administration.DiagnosticService.FILE_HANDLER", handler):
            response = self.client.post(f"{ROOT}/upload_test/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["ok"])
        self.assertEqual(response.data["steps"][0], {"name": "upload", "ok": False, "detail": "Access Denied"})
