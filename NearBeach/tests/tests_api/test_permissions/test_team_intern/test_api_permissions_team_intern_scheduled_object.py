from NearBeach.tests.utils.ScheduledObjectPermissionBase import ScheduledObjectPermissionBase
from rest_framework.test import APITestCase


class ApiTeamInternScheduledObjectPermissionTests(ScheduledObjectPermissionBase, APITestCase):
    username = "team_intern"
    password = "Test1234$"
    def test_api_permissions_team_intern_scheduled_object(self):
        """Test - API permissions for Scheduled Objects: level 2, QA Team only"""
        self.run_matrix(
            {
                "list": 200, "retrieve_admin": 403, "retrieve_qa": 200, "retrieve_missing": 404, "create": 403,
                "patch_admin": 403, "patch_qa": 200, "patch_missing": 404, "delete_admin": 403, "delete_qa": 403, "delete_missing": 404,
            }
        )
