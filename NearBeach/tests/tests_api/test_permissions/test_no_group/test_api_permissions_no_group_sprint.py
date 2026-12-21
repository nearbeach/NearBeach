from unittest.mock import patch

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.test import APITestCase

# Sprint 1 = project 1, sprint 2 = project 2, sprint 3 = requirement 1 (NearBeach_basic_setup.json).
# A sprint takes the access of its project or requirement, so the expected codes follow the project tests.


class ApiNoGroupSprintPermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user without a group can not log in, so every request is anonymous
    def setUp(self):
        self.client = APIClient()
        self.factory = APIRequestFactory()
        patcher = patch(
            "NearBeach.views.api_v1.authentication.authentication_api_view.AuthenticationView.throttle_classes",
            [],
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self._login_user()

    # OVERRIDE
    def _login_user(self):
        response = self.client.post(
            "/api/v1/authentication/",
            {"username": self.username, "password": self.password, "otp_token": ""},
            follow=True,
        )
        self.assertEqual(response.status_code, 403)

    def test_api_permissions_no_group_sprint_read(self):
        """Test - API NoGroup permissions to read sprints"""
        data_list = [
            self.URLTest("/api/v1/sprint/", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/2/member/", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/2/audit/", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/2/potential_member/?object_type=task", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/3/", {}, 403, "GET"),
            self.URLTest("/api/v1/sprint/99/", {}, 403, "GET"),
        ]
        self._run_test_array(data_list)

    def test_api_permissions_no_group_sprint_write(self):
        """Test - API NoGroup permissions to change sprints"""
        data_list = [
            self.URLTest("/api/v1/sprint/2/", {"title": "Renamed"}, 403, "PATCH"),
            self.URLTest("/api/v1/sprint/1/", {"title": "Renamed"}, 403, "PATCH"),
            self.URLTest("/api/v1/sprint/2/member/", {"object_type": "task", "object_id": [1]}, 403, "POST"),
            self.URLTest("/api/v1/sprint/1/member/", {"object_type": "task", "object_id": [1]}, 403, "POST"),
            self.URLTest("/api/v1/sprint/2/start/", {}, 403, "POST"),
            self.URLTest("/api/v1/sprint/2/finish/", {}, 403, "POST"),
            self.URLTest("/api/v1/sprint/", {"title": "API Sprint", "project": 2, "start_date": "2030-01-01T00:00:00Z", "end_date": "2030-01-02T00:00:00Z"}, 403, "POST"),
            self.URLTest("/api/v1/sprint/", {"title": "API Sprint", "project": 1, "start_date": "2030-01-01T00:00:00Z", "end_date": "2030-01-02T00:00:00Z"}, 403, "POST"),
        ]
        self._run_test_array(data_list)

    def test_api_permissions_no_group_sprint_delete(self):
        """Test - API NoGroup permissions to delete sprints"""
        data_list = [
            self.URLTest("/api/v1/sprint/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/sprint/2/", {}, 403, "DELETE"),
        ]
        self._run_test_array(data_list)
