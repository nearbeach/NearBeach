from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiTeamMemberGdprPermissionTests(BaseApiClass, APITestCase):
    username = "team_member"
    password = "Test1234$"

    def test_api_permissions_team_member_gdpr(self):
        """Test - API permissions for the GDPR wizard (only superusers may use the GDPR wizard)"""
        data_list = [
            self.URLTest("/api/v1/administration/gdpr/search/?type=user", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=user&id=9", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 9, "confirmation": "Deleting user"}, 403, "POST"),
        ]

        self._run_test_array(data_list)
