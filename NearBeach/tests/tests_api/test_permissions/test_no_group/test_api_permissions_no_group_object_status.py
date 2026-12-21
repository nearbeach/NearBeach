from django.contrib.auth.models import User

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoGroupObjectStatusPermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user in no group can not log in through the api, but can still hold a session
    def _login_user(self):
        self.client.force_login(User.objects.get(username=self.username))

    def test_api_permissions_no_group_object_status(self):
        """Test - API permissions for the object status administration (only superusers may edit the statuses)"""
        data_list = [
            self.URLTest("/api/v1/administration/object_status/project/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/object_status/task/", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/object_status/project/", {"status": "Waiting"}, 403, "POST"),
            self.URLTest("/api/v1/administration/object_status/project/4/", {"status": "Working"}, 403, "PATCH"),
            self.URLTest("/api/v1/administration/object_status/project/resort/", {"order": [1, 2, 3, 4, 5, 6]}, 403, "POST"),
            self.URLTest("/api/v1/administration/object_status/project/1/?migration_status=4", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
