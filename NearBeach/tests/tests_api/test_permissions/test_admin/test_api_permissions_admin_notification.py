from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

NEW = {
    "header": "New notification",
    "message": "Message",
    "start_date": "2024-01-01T00:00:00Z",
    "end_date": "2099-01-01T00:00:00Z",
    "location": "all",
}


class ApiAdminNotificationPermissionTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_api_permissions_admin_notification(self):
        """Test - API permissions for notifications (superusers manage notifications; anyone may read the login ones)"""
        data_list = [
            self.URLTest("/api/v1/notification/", {}, 200, "GET"),
            self.URLTest("/api/v1/notification/1/", {}, 200, "GET"),
            self.URLTest("/api/v1/notification/9999/", {}, 404, "GET"),
            self.URLTest("/api/v1/notification/1/", {"header": "Updated"}, 200, "PATCH"),
            self.URLTest("/api/v1/notification/9999/", {"header": "Updated"}, 404, "PATCH"),
            self.URLTest("/api/v1/notification/", NEW, 201, "POST"),
            self.URLTest("/api/v1/notification/", {}, 400, "POST"),
            self.URLTest("/api/v1/notification/1/", {}, 204, "DELETE"),
            self.URLTest("/api/v1/notification/9999/", {}, 404, "DELETE"),
            self.URLTest("/api/v1/notification/active/", {}, 200, "GET"),
            self.URLTest("/api/v1/notification/login/", {}, 200, "GET"),
        ]

        self._run_test_array(data_list)
