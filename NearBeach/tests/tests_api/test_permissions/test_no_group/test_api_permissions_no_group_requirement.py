from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from NearBeach.tests.utils.RequirementRelatedFixtures import RequirementRelatedFixtures
from rest_framework.test import APIClient, APIRequestFactory
from unittest.mock import patch
from rest_framework.test import APITestCase


class ApiNoGroupPermissionTests(RequirementRelatedFixtures, BaseApiClass, APITestCase):
    username = "no_group"
    password = "Test1234$"

    # OVERRIDE
    def setUp(self):
        """Method run on test start-up - sets up the test by logging in and providing the client and factory"""
        self.client = APIClient()
        self.factory = APIRequestFactory()

        # Disable throttling for the auth endpoint during tests
        patcher = patch(
            "NearBeach.views.api_v1.authentication.authentication_api_view.AuthenticationView.throttle_classes",
            [],
        )
        patcher.start()
        self.addCleanup(patcher.stop)

        self._login_user()

    # OVERRIDE
    def _login_user(self):
        """Private Method for logging user in"""
        if self.username == "":
            # No username to log in with
            return

        response = self.client.post(
            "/api/v1/authentication/",
            {
                "username": self.username,
                "password": self.password,
                "otp_token": ""
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 403)

    def test_api_permissions_no_group_requirement(self):
        """Test - API No Group Permissions for Requirement"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/6/", {}, 403, "GET"),
            #########
            # UPDATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/",
                {
                    "title": "New API Requirement Title",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/",
                {
                    "title": "New API Requirement Title",
                },
                403,
                "PATCH",
            ),
            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/",
                {
                    "title": "API Requirement",
                    "group_list": [1, 2],
                },
                403,
                "POST"
            ),
            self.URLTest(
                "/api/v1/requirement/",
                {
                    "title": "API Requirement",
                    "group_list": [1],
                },
                403,
                "POST"
            ),
            self.URLTest(
                "/api/v1/requirement/",
                {
                    "title": "API Requirement",
                    "group_list": [2],
                },
                403,
                "POST"
            ),
            self.URLTest(
                "/api/v1/requirement/",
                {
                    "title": "API Requirement",
                    "group_list": [3],
                },
                403,
                "POST"
            ),
            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/", {}, 403, "DELETE"),

            #########
            # UPDATE
            #########
            self.URLTest(
                "/api/v1/requirement/6/",
                {
                    "title": "New API Requirement Title",
                },
                403,
                "PATCH",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/9999/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)
    

    def test_api_permissions_no_group_requirement_customers(self):
        """Test - API Admin Permissions for the Requirement customers submodule"""
        data_list = [
            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/customer/",
                {
                    "id": 1,
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/customer/",
                {
                    "id": 1,
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/customer/",
                {
                    "id": 1,
                },
                403,
                "POST",
            ),

            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/customer/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/customer/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/customer/", {}, 403, "GET"),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/customer/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/1/customer/2/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/customer/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/customer/2/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/customer/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/customer/2/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_documentation(self):
        """Test - API Admin Permissions for the Requirement Documentation submodule"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/documents/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/documents/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/documents/", {}, 403, "GET"),
            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/documents/",
                {
                    "description": "Creating Folder",
                    "type": "folder",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/",
                {
                    "description": "Creating Folder",
                    "type": "folder",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/documents/",
                {
                    "description": "Creating Folder",
                    "type": "folder",
                },
                403,
                "POST",
            ),

            #########
            # UPDATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/documents/1001/",
                {
                    "description": "Rename Folder",
                    "type": "folder",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/1002/",
                {
                    "description": "Rename Folder",
                    "type": "folder",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/3/documents/1001/",
                {
                    "description": "Rename Folder",
                    "type": "folder",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/1002/",
                {
                    "description": "Rename Folder",
                    "type": "folder",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/1001/",
                {
                    "description": "Rename Folder",
                    "type": "folder",
                },
                403,
                "PATCH",
            ),

            #########
            # DELETE
            #########
            self.URLTest(
                "/api/v1/requirement/1/documents/1001/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/00000000-aaaa-4000-8000-000000000001/",
                {
                    "type": "link",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/00000000-aaaa-4000-8000-000000000002/",
                {
                    "type": "link",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/1002/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/00000000-aaaa-4000-8000-000000000003/",
                {
                    "type": "document",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/00000000-aaaa-4000-8000-000000000004/",
                {
                    "type": "link",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/1002/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/1001/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/00000000-aaaa-4000-8000-000000000003/",
                {
                    "type": "link",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/00000000-aaaa-4000-8000-000000000001/",
                {
                    "type": "document",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/00000000-aaaa-4000-8000-000000000002/",
                {
                    "type": "document",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/1/documents/00000000-aaaa-4000-8000-000000000004/",
                {
                    "type": "link",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/documents/1001/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/3/documents/1001/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/3/documents/10/",
                {
                    "type": "folder",
                },
                403,
                "DELETE",
            ),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_groups(self):
        """Test - API Admin Permissions for the Requirement Documentation submodule"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/groups/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/groups/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/groups/", {}, 403, "GET"),

            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/groups/",
                {
                    "group_list": [1],
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/groups/",
                {
                    "group_list": [1],
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/groups/",
                {
                    "group_list": [1],
                },
                403,
                "POST",
            ),

            #########
            # DELETE
            #########
            self.URLTest(
                "/api/v1/requirement/1/groups/1/",
                {},
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/2/groups/1/",
                {},
                403,
                "DELETE",
            ),
            self.URLTest(
                "/api/v1/requirement/3/groups/1/",
                {},
                403,
                "DELETE",
            ),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_links(self):
        """Test - API Admin Permissions for the Requirement Documentation submodule"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/link_list/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/link_list/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/link_list/", {}, 403, "GET"),

            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/link_list/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "relates",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/link_list/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "relates",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/link_list/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "relates",
                },
                403,
                "POST",
            ),

            #########
            # UPDATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/link_list/55/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "blocking",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/link_list/56/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "blocking",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/3/link_list/55/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "blocking",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/1/link_list/46/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "blocking",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/link_list/55/",
                {
                    "object_type": "task",
                    "object_id": "1",
                    "object_relation": "blocking",
                },
                403,
                "PATCH",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/link_list/55/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/link_list/56/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/link_list/55/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/1/link_list/46/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/link_list/55/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_notes(self):
        """Test - API Admin Permissions for the Requirement Notes submodule"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/notes/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/notes/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/notes/", {}, 403, "GET"),

            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/notes/",
                {
                    "note": "Hello World",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/notes/",
                {
                    "note": "Hello World",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/notes/",
                {
                    "note": "Hello World",
                },
                403,
                "POST",
            ),

            #########
            # UPDATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/notes/4/",
                {
                    "note": "Hello World",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/notes/11/",
                {
                    "note": "Hello World",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/1/notes/11/",
                {
                    "note": "Hello World",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/notes/4/",
                {
                    "note": "Hello World",
                },
                403,
                "PATCH",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/notes/4/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/notes/11/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/1/notes/11/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/notes/4/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_organisation(self):
        """Test - API Admin Permissions for the Requirement organisation submodule"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/organisation/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/organisation/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/organisation/", {}, 403, "GET"),

            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/organisation/",
                {
                    "id": 1,
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/organisation/",
                {
                    "id": 1,
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/organisation/",
                {
                    "id": 1,
                },
                403,
                "POST",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/organisation/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/organisation/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/organisation/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_public_link(self):
        """Test - API Admin Permissions for the Requirement public links submodule"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/public_link/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/public_link/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/public_link/", {}, 403, "GET"),

            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/public_link/",
                {},
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/public_link/",
                {},
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/public_link/",
                {},
                403,
                "POST",
            ),

            #########
            # UPDATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/public_link/fbda2f94-be7b-41e5-b93a-3ce65516d09d/",
                {
                    "is_active": "false",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/public_link/5435086c-a145-4540-bc71-35a0fd0ee171/",
                {
                    "is_active": "false",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/3/public_link/fbda2f94-be7b-41e5-b93a-3ce65516d09d/",
                {
                    "is_active": "false",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/1/public_link/5435086c-a145-4540-bc71-35a0fd0ee171/",
                {
                    "is_active": "false",
                },
                403,
                "PATCH",
            ),
            self.URLTest(
                "/api/v1/requirement/2/public_link/fbda2f94-be7b-41e5-b93a-3ce65516d09d/",
                {
                    "is_active": "false",
                },
                403,
                "PATCH",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/public_link/fbda2f94-be7b-41e5-b93a-3ce65516d09d/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/public_link/5435086c-a145-4540-bc71-35a0fd0ee171/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/public_link/fbda2f94-be7b-41e5-b93a-3ce65516d09d/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/1/public_link/5435086c-a145-4540-bc71-35a0fd0ee171/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/public_link/fbda2f94-be7b-41e5-b93a-3ce65516d09d/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_sprint_links(self):
        """Test - API Admin Permissions for the Requirement sprint link module"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/requirement/1/sprint/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/sprint/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/3/sprint/", {}, 403, "GET"),

            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/sprint/",
                {
                    "title": "API Sprint",
                    "start_date": "2026-01-05",
                    "end_date": "2026-01-12",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/sprint/",
                {
                    "title": "API Sprint",
                    "start_date": "2026-01-05",
                    "end_date": "2026-01-12",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/sprint/",
                {
                    "title": "API Sprint",
                    "start_date": "2026-01-05",
                    "end_date": "2026-01-12",
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/1/sprint/",
                {
                    "title": "API Sprint",
                },
                403,
                "POST",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/sprint/3/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/sprint/4/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/sprint/3/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/1/sprint/4/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/sprint/3/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_user_list(self):
        """Test - API Admin Permissions for the Requirement user list module"""
        data_list = [
            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/requirement/1/users/",
                {
                    "user_list": [1],
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/2/users/",
                {
                    "user_list": [2, 3],
                },
                403,
                "POST",
            ),
            self.URLTest(
                "/api/v1/requirement/3/users/",
                {
                    "user_list": [2, 3],
                },
                403,
                "POST",
            ),

            #########
            # DELETE
            #########
            self.URLTest("/api/v1/requirement/1/users/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/2/users/2/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/3/users/1/", {}, 403, "DELETE"),
            self.URLTest("/api/v1/requirement/1/users/5/", {}, 403, "DELETE"),
        ]

        self._run_test_array(data_list)

    def test_api_permissions_no_group_requirement_audit(self):
        """Test - the audit history follows the same read permission as the requirement itself"""
        data_list = [
            self.URLTest("/api/v1/requirement/1/audit/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/2/audit/", {}, 403, "GET"),
            self.URLTest("/api/v1/requirement/6/audit/", {}, 403, "GET"),
        ]
        self._run_test_array(data_list)
