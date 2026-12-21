from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoGroupChangeTaskPermissionTests(BaseApiClass, APITestCase):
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

    def test_api_permissions_change_task(self):
        """Test - API permissions for Change task as no_group (fixture RFC 1 and its task 1 are in group 1, RFC 2 and task 2 in group 2)"""
        data_list = [
            self.URLTest("/api/v1/request_for_change/2/change_task/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/1/change_task/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/change_task/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/1/change_task/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/change_task/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/change_task/9999/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/9999/change_task/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/change_task/2/audit/", {}, 403, "GET"),
            self.URLTest("/api/v1/request_for_change/2/change_task/", {'title': 'Run item', 'start_date': '2026-03-01T09:00:00Z', 'end_date': '2026-03-01T10:00:00Z', 'assigned_user': 2, 'qa_user': 3}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/1/change_task/", {'title': 'Run item', 'start_date': '2026-03-01T09:00:00Z', 'end_date': '2026-03-01T10:00:00Z', 'assigned_user': 1, 'qa_user': 7}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/change_task/", {'title': 'No dates'}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/change_task/2/", {'title': 'New title'}, 403, "PATCH"),
            self.URLTest("/api/v1/request_for_change/1/change_task/1/", {'title': 'New title'}, 403, "PATCH"),
            self.URLTest("/api/v1/request_for_change/2/change_task/1/", {'title': 'New title'}, 403, "PATCH"),
            self.URLTest("/api/v1/request_for_change/2/change_task/2/block/", {'blocked_by': 9999}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/change_task/2/status/", {'status': 4}, 403, "POST"),
            self.URLTest("/api/v1/request_for_change/2/change_task/2/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/request_for_change/1/change_task/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/request_for_change/2/change_task/9999/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
