"""Role checks for the kanban column and level endpoints.

Fixture data: kanban board 2 (QA team) has column 6 and levels 3-4, kanban board 1 is admin only.
Each role makes the same calls in the same order: list, create, edit, delete. Create needs level 3, edit 2,
delete 4. A user with no group cannot log in at all, so has no case here. The create call gives the board a second item so the delete is not refused as the last one.
"""
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class KanbanPropertyPermissionBase(BaseApiClass, APITestCase):
    password = "Test1234$"
    expected: tuple[int, int, int, int] = (403, 403, 403, 403)

    def run_role(self, base: str, item_id: int, create_data: dict) -> list[int]:
        return [
            self.client.get(base).status_code,
            self.client.post(base, create_data, format="json").status_code,
            self.client.patch(f"{base}{item_id}/", {"name": "Renamed"}, format="json").status_code,
            self.client.delete(f"{base}{item_id}/").status_code,
        ]

    def test_column_endpoints(self):
        result = self.run_role("/api/v1/kanban_board/2/kanban_column/", 6, {"name": "New", "property": "Normal"})
        self.assertEqual(tuple(result), self.expected)

    def test_level_endpoints(self):
        result = self.run_role("/api/v1/kanban_board/2/kanban_level/", 3, {"name": "New"})
        self.assertEqual(tuple(result), self.expected)

    def test_admin_only_board_is_not_reachable(self):
        if self.username == "admin":
            return
        self.assertEqual(self.client.get("/api/v1/kanban_board/1/kanban_column/").status_code, 403)


class AdminTests(KanbanPropertyPermissionBase):
    username = "admin"
    expected = (200, 201, 200, 204)


class TeamLeaderTests(KanbanPropertyPermissionBase):
    username = "team_leader"
    expected = (200, 201, 200, 204)


class TeamMemberTests(KanbanPropertyPermissionBase):
    username = "team_member"
    expected = (200, 201, 200, 403)


class TeamInternTests(KanbanPropertyPermissionBase):
    username = "team_intern"
    expected = (200, 403, 200, 403)


class ReadOnlyTests(KanbanPropertyPermissionBase):
    username = "read_only"
    expected = (200, 403, 403, 403)


class NoPermissionTests(KanbanPropertyPermissionBase):
    username = "team_no_permissions"


class NotLoggedInTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_everything_is_refused(self):
        self.client.logout()
        base = "/api/v1/kanban_board/2/kanban_column/"

        statuses = {
            self.client.get(base).status_code,
            self.client.post(base, {"name": "x"}, format="json").status_code,
            self.client.patch(f"{base}6/", {"name": "x"}, format="json").status_code,
            self.client.delete(f"{base}6/").status_code,
        }

        self.assertEqual(statuses, {403})
