from NearBeach.tests.utils.ScheduledObjectPermissionBase import ScheduledObjectPermissionBase
from rest_framework.test import APITestCase


class ApiNoPermissionScheduledObjectPermissionTests(ScheduledObjectPermissionBase, APITestCase):
    username = "team_no_permissions"
    password = "Test1234$"
    def test_api_permissions_team_no_permission_scheduled_object(self):
        """Test - API permissions for Scheduled Objects: level 0"""
        self.run_matrix(
            {
                "list": 403, "retrieve_admin": 403, "retrieve_qa": 403, "retrieve_missing": 404, "create": 403,
                "patch_admin": 403, "patch_qa": 403, "patch_missing": 404, "delete_admin": 403, "delete_qa": 403, "delete_missing": 404,
            }
        )
