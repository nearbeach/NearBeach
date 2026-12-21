from django.contrib.auth.models import User

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

# A password that passes the validators - for the users created and reset below
PASSWORD = "Role-Test-Pw-4829!"


class ApiNoGroupAdministrationPermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user in no group can not log in through the api, but can still hold a session
    def _login_user(self):
        self.client.force_login(User.objects.get(username=self.username))

    def test_api_permissions_no_group_administration(self):
        """Test - API permissions for the administration endpoints (no administration levels, so nothing is allowed)"""
        data_list = [
            self.URLTest("/api/v1/administration/permission_set/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/permission_set/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/permission_set/", {"name": "Role test permission set", "project": 1}, 403, "POST"),
            self.URLTest("/api/v1/administration/permission_set/2/", {"project": 2}, 403, "PATCH"),
            self.URLTest("/api/v1/administration/permission_set/7/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/administration/group/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/group/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/group/", {"name": "Role test group"}, 403, "POST"),
            self.URLTest("/api/v1/administration/group/2/", {"name": "Renamed QA"}, 403, "PATCH"),
            self.URLTest("/api/v1/administration/group/3/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/administration/user/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/user/3/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/user/", {"username": "roletestuser", "email": "role@example.com", "password1": PASSWORD, "password2": PASSWORD}, 403, "POST"),
            self.URLTest("/api/v1/administration/user/3/", {"first_name": "Renamed"}, 403, "PATCH"),
            self.URLTest("/api/v1/administration/user/3/password/", {"password": PASSWORD}, 403, "POST"),
            self.URLTest("/api/v1/administration/user_group/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/user_group/", {"user_list": [8], "group_list": [2], "permission_set_list": [5]}, 403, "POST"),
            self.URLTest("/api/v1/administration/user_group/6/", {"group_leader": True}, 403, "PATCH"),
            self.URLTest("/api/v1/administration/user_group/6/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
