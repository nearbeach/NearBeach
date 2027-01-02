from django.contrib.auth.models import User

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoGroupProfilePermissionTests(BaseApiClass, APITestCase):
    """Profile is about the signed-in user themselves, so every logged-in role may use it - whatever their groups"""
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user in no group cannot log in through the api, but can still hold a session
    def _login_user(self):
        self.client.force_login(User.objects.get(username=self.username))

    def test_api_permissions_no_group_profile(self):
        """Test - API NoGroup Permissions for the Profile module"""
        data_list = [
            self.URLTest("/api/v1/profile/", {}, 200, "GET"),
            self.URLTest("/api/v1/profile/", {"first_name": "Changed"}, 200, "PATCH"),
            self.URLTest("/api/v1/profile/", {"first_name": ""}, 400, "PATCH"),
            self.URLTest("/api/v1/profile/two_factor/", {}, 200, "GET"),
            self.URLTest("/api/v1/profile/two_factor/not_an_action/", {}, 404, "POST"),
            self.URLTest("/api/v1/profile/oauth_applications/", {}, 200, "GET"),
            self.URLTest("/api/v1/profile/calendar_sync/", {}, 200, "GET"),
            self.URLTest("/api/v1/profile/calendar_sync/", {"method": "off"}, 200, "PATCH"),
            self.URLTest("/api/v1/profile/calendar_sync/", {"method": "carrier_pigeon"}, 400, "PATCH"),
            self.URLTest("/api/v1/profile/calendar_sync/", {"method": "google"}, 400, "PATCH"),
            self.URLTest("/api/v1/profile/calendar_sync/retry/", {}, 200, "POST"),
            self.URLTest("/api/v1/profile/calendar_sync/google/", {}, 404, "DELETE"),
            self.URLTest("/api/v1/profile/oauth_applications/999999/", {}, 404, "DELETE"),
            self.URLTest("/api/v1/profile/password/", {"current_password": "wrong", "new_password": "Whatever-1234!"}, 400, "POST"),
            self.URLTest("/api/v1/profile/picture/", {}, 404, "DELETE"),
        ]

        self._run_test_array(data_list)
