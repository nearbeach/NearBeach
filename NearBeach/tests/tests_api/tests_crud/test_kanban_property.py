"""CRUD tests for the columns and levels of a kanban board, run as the admin.

Fixture data: kanban board 1 has columns 1-5 and levels 1-2 with card 1 in column 1 / level 1;
board 2 has column 6, levels 3-4 and card 2.
"""
from NearBeach.models.audit_log import AuditLog
from NearBeach.models.kanban_board.kanban_board import KanbanColumn, KanbanLevel
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

COLUMNS = "/api/v1/kanban_board/1/kanban_column/"
LEVELS = "/api/v1/kanban_board/1/kanban_level/"


class KanbanColumnTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_create_adds_the_column_to_the_end_and_audits(self):
        response = self.client.post(COLUMNS, {"name": "Testing", "property": "Blocked"}, format="json")

        self.assertEqual(response.status_code, 201)
        column = KanbanColumn.objects.get(pk=response.data["id"])
        self.assertEqual((column.name, column.property, column.kanban_board_id), ("Testing", "Blocked", 1))
        self.assertEqual(column.sort_number, 5)
        self.assertTrue(AuditLog.objects.filter(object_type="kanban_column", object_id=column.pk).exists())

    def test_create_with_a_bad_property_is_rejected(self):
        response = self.client.post(COLUMNS, {"name": "Testing", "property": "Nope"}, format="json")

        self.assertEqual(response.status_code, 400)

    def test_rename_and_change_property(self):
        response = self.client.patch(COLUMNS + "2/", {"name": "Stuck", "property": "Closed"}, format="json")

        self.assertEqual(response.status_code, 200)
        column = KanbanColumn.objects.get(pk=2)
        self.assertEqual((column.name, column.property), ("Stuck", "Closed"))

    def test_patch_cannot_change_the_order(self):
        self.client.patch(COLUMNS + "2/", {"sort_number": 99}, format="json")

        self.assertEqual(KanbanColumn.objects.get(pk=2).sort_number, 1)

    def test_patch_of_a_column_on_another_board_is_404(self):
        response = self.client.patch(COLUMNS + "6/", {"name": "Hijack"}, format="json")

        self.assertEqual(response.status_code, 404)
        self.assertNotEqual(KanbanColumn.objects.get(pk=6).name, "Hijack")

    def test_resort_reorders(self):
        response = self.client.post(COLUMNS + "resort/", {"order": [5, 4, 3, 2, 1]}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [5, 4, 3, 2, 1])
        self.assertEqual(KanbanColumn.objects.get(pk=5).sort_number, 0)

    def test_resort_must_list_every_column_once(self):
        for order in ([1, 2, 3], [1, 1, 2, 3, 4, 5], [1, 2, 3, 4, 6], "nope"):
            with self.subTest(order=order):
                response = self.client.post(COLUMNS + "resort/", {"order": order}, format="json")
                self.assertEqual(response.status_code, 400)

    def test_delete_moves_cards_to_the_destination(self):
        response = self.client.delete(COLUMNS + "1/?destination=3")

        self.assertEqual(response.status_code, 204)
        self.assertTrue(KanbanColumn.objects.get(pk=1).is_deleted)
        card = KanbanCard.objects.get(pk=1)
        self.assertEqual((card.kanban_column_id, card.is_deleted), (3, False))

    def test_delete_without_a_destination_removes_the_cards(self):
        response = self.client.delete(COLUMNS + "1/")

        self.assertEqual(response.status_code, 204)
        self.assertTrue(KanbanCard.objects.get(pk=1).is_deleted)

    def test_delete_with_a_bad_destination_changes_nothing(self):
        for destination in ("1", "6", "abc", "9999"):
            with self.subTest(destination=destination):
                response = self.client.delete(COLUMNS + f"1/?destination={destination}")
                self.assertEqual(response.status_code, 400)
        self.assertFalse(KanbanColumn.objects.get(pk=1).is_deleted)

    def test_the_last_column_cannot_be_deleted(self):
        KanbanColumn.objects.filter(kanban_board_id=1).exclude(pk=1).update(is_deleted=True)

        response = self.client.delete(COLUMNS + "1/")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(KanbanColumn.objects.get(pk=1).is_deleted)

    def test_list_is_ordered_and_hides_deleted(self):
        KanbanColumn.objects.filter(pk=2).update(is_deleted=True)

        response = self.client.get(COLUMNS)

        self.assertEqual([row["id"] for row in response.data], [1, 3, 4, 5])


class KanbanLevelTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_create_rename_and_delete_a_level(self):
        created = self.client.post(LEVELS, {"name": "Sprint 3"}, format="json")
        self.assertEqual(created.status_code, 201)
        level_id = created.data["id"]
        self.assertEqual(KanbanLevel.objects.get(pk=level_id).sort_number, 2)

        renamed = self.client.patch(LEVELS + f"{level_id}/", {"name": "Sprint Three"}, format="json")
        self.assertEqual(renamed.data["name"], "Sprint Three")

        deleted = self.client.delete(LEVELS + f"{level_id}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertTrue(KanbanLevel.objects.get(pk=level_id).is_deleted)

    def test_delete_moves_cards_to_the_destination_level(self):
        self.client.delete(LEVELS + "1/?destination=2")

        self.assertEqual(KanbanCard.objects.get(pk=1).kanban_level_id, 2)

    def test_resort_reorders(self):
        response = self.client.post(LEVELS + "resort/", {"order": [2, 1]}, format="json")

        self.assertEqual([row["id"] for row in response.data], [2, 1])
