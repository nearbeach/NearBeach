from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiTeamLeaderDiagnosticPermissionTests(BaseApiClass, APITestCase):
    username = "team_leader"
    password = "Test1234$"

    def test_api_permissions_team_leader_diagnostic(self):
        """Test - API permissions for the administration diagnostics (only superusers may use the diagnostics)"""
        data_list = [
            self.URLTest("/api/v1/administration/diagnostic/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/diagnostic/email_test/", {}, 403, "POST"),
            self.URLTest("/api/v1/administration/diagnostic/upload_test/", {}, 403, "POST"),
        ]

        self._run_test_array(data_list)
