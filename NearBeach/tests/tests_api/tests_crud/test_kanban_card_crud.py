"""CRUD tests for creating, reading and deleting kanban cards, run as the admin (editing is in
test_kanban_card_update.py and linking to objects in test_kanban_card_object_link.py).

Fixture data: board 1 has columns 1-5, levels 1-2 and card 1 (column 1 / level 1); board 2 has columns 6-10, levels 3-4
and card 2 (column 6 / level 3).
"""
from NearBeach.models.audit_log import AuditLog
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

BOARD_1 = "/api/v1/kanban_board/1/kanban_card/"
BOARD_2 = "/api/v1/kanban_board/2/kanban_card/"


class KanbanCardCrudTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    @staticmethod
    def _audit(card_id, action=None):
        rows = AuditLog.objects.filter(object_type="kanban_card", object_id=card_id)
        return rows.filter(action=action) if action else rows

    ###########
    # CREATE
    ###########
    def test_create_puts_the_card_at_the_end_of_the_board_and_audits(self):
        response = self.client.post(
            BOARD_1, {"title": "New", "kanban_column": 2, "kanban_level": 1}, format="json"
        )

        self.assertEqual(response.status_code, 201)
        card = KanbanCard.objects.get(pk=response.data["id"])
        self.assertEqual((card.title, card.kanban_board_id, card.creation_user.username), ("New", 1, "admin"))
        self.assertEqual(card.sort_number, KanbanCard.objects.get(pk=1).sort_number + 1)
        self.assertEqual(response.data["kanban_column"]["id"], 2)
        self.assertEqual(self._audit(card.pk, "create").count(), 1)

    def test_create_with_bad_input_is_rejected_and_nothing_is_saved(self):
        bad_inputs = {
            "no title": {"kanban_column": 2, "kanban_level": 1},
            "no column": {"title": "New", "kanban_level": 1},
            "no level": {"title": "New", "kanban_column": 2},
            "unknown column": {"title": "New", "kanban_column": 9999, "kanban_level": 1},
            "unknown level": {"title": "New", "kanban_column": 2, "kanban_level": 9999},
            "bad priority": {"title": "New", "kanban_column": 2, "kanban_level": 1, "priority": 99},
        }
        before = KanbanCard.objects.count()

        for name, data in bad_inputs.items():
            with self.subTest(name):
                self.assertEqual(self.client.post(BOARD_1, data, format="json").status_code, 400)

        self.assertEqual(KanbanCard.objects.count(), before)

    def test_create_cannot_use_a_column_or_level_from_another_board(self):
        for name, data in {
            "column": {"title": "New", "kanban_column": 6, "kanban_level": 1},
            "level": {"title": "New", "kanban_column": 2, "kanban_level": 3},
        }.items():
            with self.subTest(name):
                self.assertEqual(self.client.post(BOARD_1, data, format="json").status_code, 400)

        self.assertFalse(KanbanCard.objects.filter(title="New").exists())

    ###########
    # READ
    ###########
    def test_retrieve_returns_the_card_with_nested_column_and_level(self):
        response = self.client.get(f"{BOARD_1}1/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Administration Card")
        self.assertEqual(response.data["kanban_column"]["id"], 1)
        self.assertEqual(response.data["kanban_level"]["id"], 1)

    def test_retrieve_of_a_card_that_is_missing_deleted_archived_or_on_another_board_is_404(self):
        KanbanCard.objects.filter(pk=2).update(is_archived=True)
        deleted = KanbanCard.objects.create(
            title="Gone", sort_number=9, kanban_board_id=1, kanban_column_id=1, kanban_level_id=1,
            is_deleted=True, creation_user_id=1, change_user_id=1,
        )

        for name, url in {
            "missing": f"{BOARD_1}9999/",
            "deleted": f"{BOARD_1}{deleted.pk}/",
            "archived": f"{BOARD_2}2/",
            "other board": f"{BOARD_2}1/",
        }.items():
            with self.subTest(name):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_list_returns_only_the_cards_on_the_board(self):
        response = self.client.get(BOARD_1)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([card["id"] for card in response.data["results"]], [1])

    ###########
    # DELETE
    ###########
    def test_delete_is_soft_and_a_second_delete_is_404(self):
        response = self.client.delete(f"{BOARD_1}1/")

        self.assertEqual(response.status_code, 204)
        card = KanbanCard.objects.get(pk=1)
        self.assertTrue(card.is_deleted)
        self.assertEqual(card.change_user.username, "admin")
        self.assertEqual(self.client.delete(f"{BOARD_1}1/").status_code, 404)

    def test_delete_of_a_card_on_another_board_is_404_and_changes_nothing(self):
        response = self.client.delete(f"{BOARD_1}2/")

        self.assertEqual(response.status_code, 404)
        self.assertFalse(KanbanCard.objects.get(pk=2).is_deleted)

    def test_delete_is_audited_against_the_card(self):
        self.client.delete(f"{BOARD_1}1/")

        self.assertEqual(self._audit(1, "delete").count(), 1)

    def test_a_deleted_card_is_not_on_the_board(self):
        self.client.delete(f"{BOARD_1}1/")

        response = self.client.get("/api/v1/kanban_board/1/")

        self.assertEqual(response.data["kanban_card"], [])

    ###########
    # UPDATE - audit and board scoping (the rest is in test_kanban_card_update.py)
    ###########
    def test_patch_is_audited_with_only_the_changed_fields(self):
        self.client.patch(f"{BOARD_1}1/", {"title": "Edited"}, format="json")

        rows = self._audit(1, "update")
        self.assertEqual(rows.count(), 1)
        self.assertEqual(list(rows[0].changes), ["title"])

    def test_patch_that_changes_nothing_writes_no_audit_row(self):
        self.client.patch(f"{BOARD_1}1/", {"title": "Administration Card"}, format="json")

        self.assertFalse(self._audit(1).exists())

    def test_patch_of_a_card_on_another_board_is_404(self):
        response = self.client.patch(f"{BOARD_1}2/", {"title": "Hijack"}, format="json")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(KanbanCard.objects.get(pk=2).title, "QA Team Card")

    def test_patch_cannot_move_a_card_to_another_boards_column(self):
        response = self.client.patch(f"{BOARD_1}1/", {"kanban_column": 6}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(KanbanCard.objects.get(pk=1).kanban_column_id, 1)
