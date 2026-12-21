"""Role checks for the kanban board and kanban card endpoints - no group.

Fixture data: kanban board 1 is admin only, kanban board 2 belongs to group 2 and holds card 2. Every call is refused.
"""
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APIClient, APIRequestFactory
from unittest.mock import patch
from rest_framework.test import APITestCase



class ApiNoGroupKanbanPermissionTests(BaseApiClass, APITestCase):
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


    def test_api_permissions_no_group_kanban_board(self):
        """Test - API no group is refused on the kanban board"""
        data_list = [
            self.URLTest("/api/v1/kanban_board/", {}, 403, "GET"),
            self.URLTest("/api/v1/kanban_board/1/", {}, 403, "GET"),
            self.URLTest("/api/v1/kanban_board/2/", {}, 403, "GET"),
            self.URLTest("/api/v1/kanban_board/999/", {}, 403, "GET"),
            self.URLTest("/api/v1/kanban_board/2/groups/", {}, 403, "GET"),
            self.URLTest("/api/v1/kanban_board/2/public_link/", {}, 403, "GET"),
            self.URLTest("/api/v1/kanban_board/2/", {"title": "Renamed"}, 403, "PATCH"),
            self.URLTest(
                "/api/v1/kanban_board/",
                {"title": "New board", "status": "Open", "group_list": [2]},
                403,
                "POST",
            ),
            self.URLTest("/api/v1/kanban_board/2/", {}, 403, "DELETE"),
        ]
        self._run_test_array(data_list)

    def test_api_permissions_no_group_kanban_card(self):
        """Test - API no group is refused on kanban cards (JSON bodies, as the frontend sends them)"""
        base = "/api/v1/kanban_board/2/kanban_card/"
        calls = [
            ("GET", base + "2/", {}),
            ("PATCH", base + "2/", {"title": "Renamed"}),
            ("POST", base, {"title": "New card", "kanban_column": 6, "kanban_level": 3}),
            ("DELETE", base + "2/", {}),
        ]
        for method, url, data in calls:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method.lower())(url, data, format="json")
                self.assertEqual(response.status_code, 403)
