"""Role checks for the kanban board and kanban card endpoints - admin.

Fixture data: kanban board 1 is admin only (group 1), kanban board 2 belongs to group 2 and holds column 6, level 3
and card 2. Board 999 does not exist. Kanban board permission level for this role: 4.
"""
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class ApiAdminKanbanPermissionTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_api_permissions_admin_kanban_board(self):
        """Test - API admin permissions for the kanban board"""
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/kanban_board/", {}, 200, "GET"),
            self.URLTest("/api/v1/kanban_board/1/", {}, 200, "GET"),
            self.URLTest("/api/v1/kanban_board/2/", {}, 200, "GET"),
            self.URLTest("/api/v1/kanban_board/999/", {}, 404, "GET"),
            self.URLTest("/api/v1/kanban_board/1/groups/", {}, 200, "GET"),
            self.URLTest("/api/v1/kanban_board/2/groups/", {}, 200, "GET"),
            self.URLTest("/api/v1/kanban_board/1/public_link/", {}, 200, "GET"),
            self.URLTest("/api/v1/kanban_board/2/public_link/", {}, 200, "GET"),
            #########
            # UPDATE
            #########
            self.URLTest("/api/v1/kanban_board/1/", {"title": "Renamed"}, 200, "PATCH"),
            self.URLTest("/api/v1/kanban_board/2/", {"title": "Renamed"}, 200, "PATCH"),
            self.URLTest("/api/v1/kanban_board/999/", {"title": "Renamed"}, 404, "PATCH"),
            #########
            # CREATE
            #########
            self.URLTest(
                "/api/v1/kanban_board/",
                {"title": "New board", "status": "Open", "group_list": [1, 2]},
                201,
                "POST",
            ),
            #########
            # DELETE
            #########
            self.URLTest("/api/v1/kanban_board/1/", {}, 204, "DELETE"),
            self.URLTest("/api/v1/kanban_board/2/", {}, 204, "DELETE"),
            self.URLTest("/api/v1/kanban_board/999/", {}, 404, "DELETE"),
        ]
        self._run_test_array(data_list)

    def test_api_permissions_admin_kanban_card(self):
        """Test - API admin permissions for kanban cards (JSON bodies, as the frontend sends them)"""
        base = "/api/v1/kanban_board/2/kanban_card/"
        calls = [
            ("GET", base + "2/", {}, 200),
            ("GET", base + "999/", {}, 404),
            ("PATCH", base + "2/", {"title": "Renamed"}, 200),
            ("POST", base, {"title": "New card", "kanban_column": 6, "kanban_level": 3}, 201),
            ("DELETE", base + "2/", {}, 204),
        ]
        for method, url, data, expected in calls:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method.lower())(url, data, format="json")
                self.assertEqual(response.status_code, expected)
