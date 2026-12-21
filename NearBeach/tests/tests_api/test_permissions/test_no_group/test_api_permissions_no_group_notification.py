from django.contrib.auth.models import User

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

NEW = {
    "header": "New notification",
    "message": "Message",
    "start_date": "2024-01-01T00:00:00Z",
    "end_date": "2099-01-01T00:00:00Z",
    "location": "all",
}


class ApiNoGroupNotificationPermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user in no group can not log in through the api, but can still hold a session
    def _login_user(self):
        self.client.force_login(User.objects.get(username=self.username))

    def test_api_permissions_no_group_notification(self):
        """Test - API permissions for notifications (only superusers manage notifications; anyone may read the login ones)"""
        data_list = [
            self.URLTest("/api/v1/notification/", {}, 403, "GET"),
            self.URLTest("/api/v1/notification/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/notification/1/", {"header": "Updated"}, 403, "PATCH"),
            self.URLTest("/api/v1/notification/", NEW, 403, "POST"),
            self.URLTest("/api/v1/notification/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/notification/active/", {}, 200, "GET"),
            self.URLTest("/api/v1/notification/login/", {}, 200, "GET"),
        ]

        self._run_test_array(data_list)
