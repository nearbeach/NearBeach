from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoPermissionObjectStatusPermissionTests(BaseApiClass, APITestCase):
    username = "team_no_permissions"
    password = "Test1234$"

    def test_api_permissions_no_permission_object_status(self):
        """Test - API permissions for the object status administration (only superusers may edit the statuses)"""
        data_list = [
            self.URLTest("/api/v1/administration/object_status/project/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/object_status/task/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/object_status/project/", {"status": "Waiting"}, 403, "POST"),
            self.URLTest("/api/v1/administration/object_status/project/4/", {"status": "Working"}, 403, "PATCH"),
            self.URLTest("/api/v1/administration/object_status/project/resort/", {"order": [1, 2, 3, 4, 5, 6]}, 403, "POST"),
            self.URLTest("/api/v1/administration/object_status/project/1/?migration_status=4", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
