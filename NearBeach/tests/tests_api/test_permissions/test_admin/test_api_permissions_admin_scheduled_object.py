from NearBeach.tests.utils.ScheduledObjectPermissionBase import ScheduledObjectPermissionBase
from rest_framework.test import APITestCase


class ApiAdminScheduledObjectPermissionTests(ScheduledObjectPermissionBase, APITestCase):
    username = "admin"
    password = "Test1234$"
    def test_api_permissions_admin_scheduled_object(self):
        """Test - API permissions for Scheduled Objects: level 4 on both groups"""
        self.run_matrix(
            {
                "list": 200, "retrieve_admin": 200, "retrieve_qa": 200, "retrieve_missing": 404, "create": 201,
                "patch_admin": 200, "patch_qa": 200, "patch_missing": 404, "delete_admin": 204, "delete_qa": 204, "delete_missing": 404,
            }
        )
