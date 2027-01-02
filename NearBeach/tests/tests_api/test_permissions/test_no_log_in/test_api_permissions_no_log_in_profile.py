from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoLogInProfilePermissionTests(BaseApiClass, APITestCase):
    """Not logged-in users can not reach any profile endpoint"""

    def test_api_permissions_no_log_in_profile(self):
        """Test - API NoLogIn Permissions for the Profile module"""
        data_list = [
            self.URLTest("/api/v1/profile/", {}, 403, "GET"),
            self.URLTest("/api/v1/profile/", {"first_name": "Changed"}, 403, "PATCH"),
            self.URLTest("/api/v1/profile/password/", {"current_password": "x", "new_password": "y"}, 403, "POST"),
            self.URLTest("/api/v1/profile/picture/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/profile/two_factor/", {}, 403, "GET"),
            self.URLTest("/api/v1/profile/two_factor/totp_begin/", {}, 403, "POST"),
            self.URLTest("/api/v1/profile/oauth_applications/", {}, 403, "GET"),
            self.URLTest("/api/v1/profile/calendar_sync/", {}, 403, "GET"),
            self.URLTest("/api/v1/profile/calendar_sync/", {"method": "off"}, 403, "PATCH"),
            self.URLTest("/api/v1/profile/calendar_sync/retry/", {}, 403, "POST"),
            self.URLTest("/api/v1/profile/calendar_sync/google/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/profile/calendar_sync/google/connect/", {}, 403, "GET"),
            self.URLTest("/api/v1/profile/calendar_sync/google/callback/", {}, 403, "GET"),
            self.URLTest("/api/v1/profile/oauth_applications/", {}, 403, "POST"),
            self.URLTest("/api/v1/profile/oauth_applications/1/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
