from NearBeach.tests.utils.ScheduledObjectPermissionBase import ScheduledObjectPermissionBase
from rest_framework.test import APITestCase


class ApiNoGroupScheduledObjectPermissionTests(ScheduledObjectPermissionBase, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user with no group can not log in (403), so every request below is unauthenticated
    def _login_user(self):
        response = self.client.post(
            "/api/v1/authentication/",
            {"username": self.username, "password": self.password, "otp_token": ""},
            follow=True,
        )
        self.assertEqual(response.status_code, 403)

    def test_api_permissions_no_group_scheduled_object(self):
        """Test - API permissions for Scheduled Objects: no group at all"""
        self.run_matrix(
            {
                "list": 403, "retrieve_admin": 403, "retrieve_qa": 403, "retrieve_missing": 403, "create": 403,
                "patch_admin": 403, "patch_qa": 403, "patch_missing": 403, "delete_admin": 403, "delete_qa": 403, "delete_missing": 403,
            }
        )
