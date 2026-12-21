from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiAdminObjectStatusPermissionTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_api_permissions_admin_object_status(self):
        """Test - API permissions for the object status administration (superusers only)"""
        data_list = [
            self.URLTest("/api/v1/administration/object_status/project/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/object_status/task/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/object_status/requirement/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/object_status/requirement_item/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/object_status/banana/", {}, 404, "GET"),
            self.URLTest("/api/v1/administration/object_status/project/", {"status": "Waiting", "higher_order_status": "Blocked"}, 201, "POST"),
            self.URLTest("/api/v1/administration/object_status/project/", {}, 400, "POST"),
            self.URLTest("/api/v1/administration/object_status/project/4/", {"status": "Working"}, 200, "PATCH"),
            self.URLTest("/api/v1/administration/object_status/project/999/", {"status": "Working"}, 404, "PATCH"),
            self.URLTest("/api/v1/administration/object_status/project/4/", {"status": "Closed"}, 400, "PATCH"),
            self.URLTest("/api/v1/administration/object_status/project/resort/", {"order": [6, 5, 4, 3, 2, 1]}, 400, "POST"),
            self.URLTest("/api/v1/administration/object_status/task/resort/", {"order": [6, 5, 4, 3, 2, 1]}, 200, "POST"),
            self.URLTest("/api/v1/administration/object_status/task/resort/", {"order": [1]}, 400, "POST"),
            self.URLTest("/api/v1/administration/object_status/task/1/?migration_status=4", {}, 200, "DELETE"),
            self.URLTest("/api/v1/administration/object_status/task/2/", {}, 400, "DELETE"),
            self.URLTest("/api/v1/administration/object_status/task/999/?migration_status=4", {}, 404, "DELETE"),
        ]

        self._run_test_array(data_list)
