from django.contrib.auth.models import User

from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiNoGroupGdprPermissionTests(BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE - a user in no group can not log in through the api, but can still hold a session
    def _login_user(self):
        self.client.force_login(User.objects.get(username=self.username))

    def test_api_permissions_no_group_gdpr(self):
        """Test - API permissions for the GDPR wizard (only superusers may use the GDPR wizard)"""
        data_list = [
            self.URLTest("/api/v1/administration/gdpr/search/?type=user", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=user&id=9", {}, 403, "GET"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 9, "confirmation": "Deleting user"}, 403, "POST"),
        ]

        self._run_test_array(data_list)
