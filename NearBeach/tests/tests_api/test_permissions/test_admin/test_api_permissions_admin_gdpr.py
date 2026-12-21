from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiAdminGdprPermissionTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_api_permissions_admin_gdpr(self):
        """Test - API permissions for the GDPR wizard (superusers only)"""
        data_list = [
            self.URLTest("/api/v1/administration/gdpr/search/?type=user&search=team", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/gdpr/search/?type=customer", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/gdpr/search/?type=organisation", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/gdpr/search/?type=banana", {}, 400, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=customer&id=1", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=organisation&id=1", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=user&id=9", {}, 200, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=user&id=999", {}, 404, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=user&id=1", {}, 400, "GET"),
            self.URLTest("/api/v1/administration/gdpr/preview/?type=customer", {}, 400, "GET"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 9, "confirmation": "nope"}, 400, "POST"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 1, "confirmation": "Deleting user"}, 400, "POST"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 999, "confirmation": "Deleting user"}, 404, "POST"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 9, "confirmation": "Deleting user"}, 200, "POST"),
            self.URLTest("/api/v1/administration/gdpr/erase/", {"type": "user", "id": 9, "confirmation": "Deleting user"}, 404, "POST"),
            # The actions only answer their own method
            self.URLTest("/api/v1/administration/gdpr/erase/", {}, 405, "GET"),
            self.URLTest("/api/v1/administration/gdpr/search/", {}, 405, "POST"),
        ]

        self._run_test_array(data_list)
