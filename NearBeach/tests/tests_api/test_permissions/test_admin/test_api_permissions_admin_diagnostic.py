import shutil
import tempfile
from types import SimpleNamespace
from unittest import mock

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from NearBeach.services.document.file_handler.LocalFileHandler import LocalFileHandler
from rest_framework.test import APITestCase


class ApiAdminDiagnosticPermissionTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def setUp(self):
        super().setUp()

        # The upload test writes a file - keep it out of the real private media folder
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        patcher = mock.patch(
            "NearBeach.services.administration.DiagnosticService.FILE_HANDLER",
            LocalFileHandler(SimpleNamespace(PRIVATE_MEDIA_ROOT=folder)),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_api_permissions_admin_diagnostic(self):
        """Test - API permissions for the administration diagnostics (superusers only)"""
        data_list = [
            self.URLTest("/api/v1/administration/diagnostic/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/diagnostic/email_test/", {}, 200, "POST"),
            self.URLTest("/api/v1/administration/diagnostic/upload_test/", {}, 200, "POST"),
            # The actions only answer POST
            self.URLTest("/api/v1/administration/diagnostic/email_test/", {}, 405, "GET"),
            self.URLTest("/api/v1/administration/diagnostic/upload_test/", {}, 405, "GET"),
        ]

        self._run_test_array(data_list)
