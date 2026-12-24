"""CRUD tests for the kanban board endpoints, run as the admin.

Fixture data: kanban board 1 (admin only, group 1) has columns 1-5, levels 1-2 and card 1; board 2 (group 2) has
columns 6-10, levels 3-4 and card 2. Both boards are Open. Groups 1-4 exist; the admin belongs to groups 1 and 2.
"""
from NearBeach.models.audit_log import AuditLog
from NearBeach.models.kanban_board.kanban_board import KanbanBoard
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models import PublicLink
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

BOARDS = "/api/v1/kanban_board/"



class KanbanBoardCrudTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    @staticmethod
    def _audit(board_id, action=None):
        rows = AuditLog.objects.filter(object_type="kanban_board", object_id=board_id)
        return rows.filter(action=action) if action else rows

    ###########
    # CREATE
    ###########
    def test_create_saves_the_board_its_groups_and_an_audit_row(self):
        response = self.client.post(
            BOARDS, {"title": "Roadmap", "status": "Open", "group_list": [1, 2]}, format="json"
        )

        self.assertEqual(response.status_code, 201)
        board = KanbanBoard.objects.get(pk=response.data["id"])
        self.assertEqual((board.title, board.creation_user.username), ("Roadmap", "admin"))
        groups = ObjectAssignment.objects.filter(kanban_board=board, is_deleted=False).values_list("group_id", flat=True)
        self.assertCountEqual(groups, [1, 2])
        self.assertEqual(self._audit(board.pk).count(), 1)
        self.assertEqual(self._audit(board.pk)[0].action, "create")

    def test_create_without_a_status_makes_an_open_board(self):
        response = self.client.post(BOARDS, {"title": "Roadmap", "group_list": [2]}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(KanbanBoard.objects.get(pk=response.data["id"]).status, "Open")

    def test_create_with_bad_input_is_rejected_and_nothing_is_saved(self):
        bad_inputs = {
            "no title": {"status": "Open", "group_list": [2]},
            "unknown status": {"title": "Roadmap", "status": "Nope", "group_list": [2]},
            "unknown group": {"title": "Roadmap", "status": "Open", "group_list": [9999]},
        }
        before = KanbanBoard.objects.count()

        for name, data in bad_inputs.items():
            with self.subTest(name):
                response = self.client.post(BOARDS, data, format="json")
                self.assertEqual(response.status_code, 400)

        self.assertEqual(KanbanBoard.objects.count(), before)
        self.assertFalse(AuditLog.objects.filter(object_type="kanban_board", action="create").exists())

    def test_create_refuses_a_group_the_user_is_not_in(self):
        response = self.client.post(BOARDS, {"title": "Roadmap", "status": "Open", "group_list": [3]}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(KanbanBoard.objects.filter(title="Roadmap").exists())

    ###########
    # READ
    ###########
    def test_retrieve_nests_columns_levels_cards_groups_and_hides_deleted_children(self):
        KanbanCard.objects.filter(pk=2).update(is_deleted=True)
        KanbanCard.objects.create(
            title="Archived", sort_number=5, kanban_board_id=2, kanban_column_id=6, kanban_level_id=3,
            is_archived=True, creation_user_id=1, change_user_id=1,
        )

        response = self.client.get(f"{BOARDS}2/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Kanban QA Team")
        self.assertEqual([c["id"] for c in response.data["kanban_column"]], [6, 7, 8, 9, 10])
        self.assertEqual([level["id"] for level in response.data["kanban_level"]], [3, 4])
        self.assertEqual(response.data["kanban_card"], [])
        self.assertIn(2, [group["id"] for group in response.data["group_list"]])

    def test_retrieve_of_a_deleted_board_is_404(self):
        KanbanBoard.objects.filter(pk=2).update(is_deleted=True)

        self.assertEqual(self.client.get(f"{BOARDS}2/").status_code, 404)

    def test_list_shows_only_boards_the_user_can_see_and_hides_deleted(self):
        ids = [row["id"] for row in self.client.get(BOARDS).data["results"]]
        self.assertCountEqual(ids, [1, 2])

        KanbanBoard.objects.filter(pk=2).update(is_deleted=True)
        ids = [row["id"] for row in self.client.get(BOARDS).data["results"]]
        self.assertEqual(ids, [1])

    def test_list_search_by_title_and_by_id(self):
        by_title = self.client.get(BOARDS, {"search": "QA"}).data["results"]
        by_id = self.client.get(BOARDS, {"search": "1"}).data["results"]

        self.assertEqual([row["id"] for row in by_title], [2])
        self.assertIn(1, [row["id"] for row in by_id])

    def test_list_hides_closed_boards_unless_asked(self):
        KanbanBoard.objects.filter(pk=2).update(status="Closed")

        hidden = [row["id"] for row in self.client.get(BOARDS).data["results"]]
        shown = [row["id"] for row in self.client.get(BOARDS, {"show_closed": "true"}).data["results"]]

        self.assertEqual(hidden, [1])
        self.assertCountEqual(shown, [1, 2])

    ###########
    # UPDATE
    ###########
    def test_patch_renames_the_board_and_audits_only_the_changed_field(self):
        response = self.client.patch(f"{BOARDS}2/", {"title": "Renamed"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(KanbanBoard.objects.get(pk=2).title, "Renamed")
        self.assertEqual(KanbanBoard.objects.get(pk=2).change_user.username, "admin")
        rows = self._audit(2, "update")
        self.assertEqual(rows.count(), 1)
        self.assertEqual(list(rows[0].changes), ["title"])
        self.assertEqual(rows[0].changes["title"], {"old": "Kanban QA Team", "new": "Renamed"})

    def test_patch_that_changes_nothing_writes_no_audit_row(self):
        self.client.patch(f"{BOARDS}2/", {"title": "Kanban QA Team"}, format="json")

        self.assertFalse(self._audit(2).exists())

    def test_patch_with_bad_status_is_rejected_and_nothing_changes(self):
        response = self.client.patch(f"{BOARDS}2/", {"status": "Nope"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(KanbanBoard.objects.get(pk=2).status, "Open")
        self.assertFalse(self._audit(2).exists())

    def test_patch_closing_a_board_is_audited(self):
        response = self.client.patch(f"{BOARDS}2/", {"status": "Closed"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(KanbanBoard.objects.get(pk=2).status, "Closed")
        self.assertEqual(self._audit(2, "status_change").count(), 1)

    def test_patch_merges_meta_data(self):
        self.client.patch(f"{BOARDS}2/", {"meta_data": {"plugin": {"a": 1}}}, format="json")
        self.client.patch(f"{BOARDS}2/", {"meta_data": {"other": True}}, format="json")

        self.assertEqual(KanbanBoard.objects.get(pk=2).meta_data, {"plugin": {"a": 1}, "other": True})

    ###########
    # DELETE
    ###########
    def test_delete_is_soft_audited_and_a_second_delete_is_404(self):
        response = self.client.delete(f"{BOARDS}2/")

        self.assertEqual(response.status_code, 204)
        board = KanbanBoard.objects.get(pk=2)
        self.assertTrue(board.is_deleted)
        self.assertEqual(board.change_user.username, "admin")
        self.assertEqual(self._audit(2, "delete").count(), 1)
        self.assertEqual(self.client.delete(f"{BOARDS}2/").status_code, 404)
        self.assertEqual(self._audit(2, "delete").count(), 1)

    ###########
    # GROUPS, USERS AND PUBLIC LINKS - these must attach to the kanban board, not to the project with the same id
    ###########
    def test_adding_a_group_attaches_it_to_the_board(self):
        response = self.client.post(f"{BOARDS}2/groups/", {"group_list": [1]}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            ObjectAssignment.objects.filter(kanban_board_id=2, group_id=1, is_deleted=False).exists()
        )
        self.assertFalse(ObjectAssignment.objects.filter(project_id=2, group_id=1, is_deleted=False).exists())
        self.assertIn(1, [group["id"] for group in response.data["group_list"]])

    def test_the_group_list_is_the_boards_groups(self):
        response = self.client.get(f"{BOARDS}1/groups/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([group["id"] for group in response.data["group_list"]], [1])

    def test_removing_a_group_detaches_it_from_the_board(self):
        self.client.post(f"{BOARDS}2/groups/", {"group_list": [1]}, format="json")

        response = self.client.delete(f"{BOARDS}2/groups/2/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(ObjectAssignment.objects.filter(kanban_board_id=2, group_id=2, is_deleted=False).exists())

    def test_adding_and_removing_a_user_uses_the_board(self):
        project_rows = ObjectAssignment.objects.filter(project_id=2, assigned_user_id=2, is_deleted=False).count()
        response = self.client.post(f"{BOARDS}2/users/", {"user_list": [2]}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(ObjectAssignment.objects.filter(kanban_board_id=2, assigned_user_id=2, is_deleted=False).exists())
        self.assertEqual(
            ObjectAssignment.objects.filter(project_id=2, assigned_user_id=2, is_deleted=False).count(), project_rows
        )

        response = self.client.delete(f"{BOARDS}2/users/2/")
        self.assertIn(response.status_code, (200, 204))
        self.assertFalse(ObjectAssignment.objects.filter(kanban_board_id=2, assigned_user_id=2, is_deleted=False).exists())

    def test_public_link_create_list_and_delete_use_the_board(self):
        project_links = PublicLink.objects.filter(project_id=2, is_deleted=False).count()
        response = self.client.post(f"{BOARDS}2/public_link/", {}, format="json")
        self.assertEqual(response.status_code, 201)
        link_id = response.data["public_link_id"] if "public_link_id" in response.data else response.data["id"]
        self.assertTrue(PublicLink.objects.filter(kanban_board_id=2, is_deleted=False).exists())
        self.assertEqual(PublicLink.objects.filter(project_id=2, is_deleted=False).count(), project_links)

        listing = self.client.get(f"{BOARDS}2/public_link/")
        self.assertEqual(len(listing.data), PublicLink.objects.filter(kanban_board_id=2, is_deleted=False).count())

        response = self.client.delete(f"{BOARDS}2/public_link/{link_id}/")
        self.assertIn(response.status_code, (200, 204))
        self.assertFalse(PublicLink.objects.filter(pk=link_id, is_deleted=False).exists())
