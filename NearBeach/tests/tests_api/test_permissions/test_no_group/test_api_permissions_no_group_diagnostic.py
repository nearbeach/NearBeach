from django.contrib.auth.models import User

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoGroupDiagnosticPermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user in no group can not log in through the api, but can still hold a session
    def _login_user(self):
        self.client.force_login(User.objects.get(username=self.username))

    def test_api_permissions_no_group_diagnostic(self):
        """Test - API permissions for the administration diagnostics (only superusers may use the diagnostics)"""
        data_list = [
            self.URLTest("/api/v1/administration/diagnostic/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/diagnostic/email_test/", {}, 403, "POST"),
            self.URLTest("/api/v1/administration/diagnostic/upload_test/", {}, 403, "POST"),
        ]

        self._run_test_array(data_list)
