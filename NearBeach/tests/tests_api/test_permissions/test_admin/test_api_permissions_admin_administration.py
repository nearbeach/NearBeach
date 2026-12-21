from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

# A password that passes the validators - for the users created and reset below
PASSWORD = "Role-Test-Pw-4829!"


class ApiAdminAdministrationPermissionTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_api_permissions_admin_administration(self):
        """Test - API permissions for the administration endpoints (superusers and holders of administration levels)"""
        data_list = [
            # Permission sets
            self.URLTest("/api/v1/administration/permission_set/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/permission_set/2/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/permission_set/999/", {}, 404, "GET"),
            self.URLTest("/api/v1/administration/permission_set/", {"name": "Role test permission set", "project": 1}, 201, "POST"),
            self.URLTest("/api/v1/administration/permission_set/", {}, 400, "POST"),
            self.URLTest("/api/v1/administration/permission_set/2/", {"project": 2}, 200, "PATCH"),
            self.URLTest("/api/v1/administration/permission_set/999/", {"project": 2}, 404, "PATCH"),
            self.URLTest("/api/v1/administration/permission_set/1/", {"project": 2}, 400, "PATCH"),
            self.URLTest("/api/v1/administration/permission_set/7/", {}, 204, "DELETE"),
            self.URLTest("/api/v1/administration/permission_set/1/", {}, 400, "DELETE"),
            self.URLTest("/api/v1/administration/permission_set/999/", {}, 404, "DELETE"),
            # Groups
            self.URLTest("/api/v1/administration/group/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/group/2/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/group/999/", {}, 404, "GET"),
            self.URLTest("/api/v1/administration/group/", {"name": "Role test group"}, 201, "POST"),
            self.URLTest("/api/v1/administration/group/", {}, 400, "POST"),
            self.URLTest("/api/v1/administration/group/2/", {"name": "Renamed QA"}, 200, "PATCH"),
            self.URLTest("/api/v1/administration/group/999/", {"name": "x"}, 404, "PATCH"),
            self.URLTest("/api/v1/administration/group/1/", {"name": "x"}, 400, "PATCH"),
            self.URLTest("/api/v1/administration/group/3/", {}, 204, "DELETE"),
            self.URLTest("/api/v1/administration/group/1/", {}, 400, "DELETE"),
            self.URLTest("/api/v1/administration/group/999/", {}, 404, "DELETE"),
            # Users
            self.URLTest("/api/v1/administration/user/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/user/3/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/user/999/", {}, 404, "GET"),
            self.URLTest("/api/v1/administration/user/", {"username": "roletestuser", "email": "role@example.com", "password1": PASSWORD, "password2": PASSWORD}, 201, "POST"),
            self.URLTest("/api/v1/administration/user/", {}, 400, "POST"),
            self.URLTest("/api/v1/administration/user/3/", {"first_name": "Renamed"}, 200, "PATCH"),
            self.URLTest("/api/v1/administration/user/999/", {"first_name": "x"}, 404, "PATCH"),
            self.URLTest("/api/v1/administration/user/1/", {"is_active": False}, 400, "PATCH"),
            self.URLTest("/api/v1/administration/user/3/password/", {"password": PASSWORD}, 204, "POST"),
            self.URLTest("/api/v1/administration/user/3/password/", {"password": "x"}, 400, "POST"),
            self.URLTest("/api/v1/administration/user/999/password/", {"password": PASSWORD}, 404, "POST"),
            self.URLTest("/api/v1/administration/user/3/", {}, 405, "DELETE"),
            # Who holds what
            self.URLTest("/api/v1/administration/user_group/", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/user_group/", {"user_list": [8], "group_list": [2], "permission_set_list": [5]}, 201, "POST"),
            self.URLTest("/api/v1/administration/user_group/", {}, 400, "POST"),
            self.URLTest("/api/v1/administration/user_group/6/", {"group_leader": True}, 200, "PATCH"),
            self.URLTest("/api/v1/administration/user_group/999/", {"group_leader": True}, 404, "PATCH"),
            self.URLTest("/api/v1/administration/user_group/6/", {}, 204, "DELETE"),
            self.URLTest("/api/v1/administration/user_group/999/", {}, 404, "DELETE"),
        ]

        self._run_test_array(data_list)
