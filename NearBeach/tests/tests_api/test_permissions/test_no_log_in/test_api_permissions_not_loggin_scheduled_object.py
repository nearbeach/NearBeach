from NearBeach.tests.utils.ScheduledObjectPermissionBase import ScheduledObjectPermissionBase
from rest_framework.test import APITestCase


class ApiNoLogInScheduledObjectPermissionTests(ScheduledObjectPermissionBase, APITestCase):

    def test_api_permissions_not_loggin_scheduled_object(self):
        """Test - API permissions for Scheduled Objects: not logged in"""
        self.run_matrix(
            {
                "list": 403, "retrieve_admin": 403, "retrieve_qa": 403, "retrieve_missing": 403, "create": 403,
                "patch_admin": 403, "patch_qa": 403, "patch_missing": 403, "delete_admin": 403, "delete_qa": 403, "delete_missing": 403,
            }
        )
