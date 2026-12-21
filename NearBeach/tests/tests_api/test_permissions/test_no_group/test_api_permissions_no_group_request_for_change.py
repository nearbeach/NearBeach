from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoGroupRequestForChangePermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    def _login_user(self):
        """A user without a group can not log in - the requests below all run signed out"""
        response = self.client.post(
            "/api/v1/authentication/",
            {"username": self.username, "password": self.password, "otp_token": ""},
            follow=True,
        )
        self.assertEqual(response.status_code, 403)

    def test_api_permissions_request_for_change(self):
        """Test - API permissions for Request for change as no_group (fixture RFC 1 is in group 1, RFC 2 in group 2)"""
        data_list = [
            self.URLTest("/api/v1/request_for_change/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/9999/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/approvals/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/1/audit/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/1/", {'title': 'New API RFC Title'}, 403, "PATCH"),
            self.URLTest("/api/v1/request_for_change/2/", {'title': 'New API RFC Title'}, 403, "PATCH"),
            self.URLTest("/api/v1/request_for_change/9999/", {'title': 'New API RFC Title'}, 403, "PATCH"),
            self.URLTest("/api/v1/request_for_change/", {'title': 'API RFC', 'group_list': [2]}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/", {'title': 'API RFC', 'group_list': [1, 2]}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/", {'title': 'API RFC', 'group_list': [1]}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/", {'title': 'API RFC', 'group_list': [3]}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/", {'title': 'API RFC'}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/approve/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/submit/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/approve/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/reject/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/status/", {'status': 4}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/status/", {'status': 1}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/1/submit/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/1/status/", {'status': 1}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/9999/submit/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/9999/approve/", {}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/9999/status/", {'status': 4}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/request_for_change/2/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/request_for_change/9999/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
