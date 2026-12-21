"""CRUD tests for moving and editing a kanban card, run as the admin.

Fixture data: kanban board 1 has columns 1-5 and levels 1-2; card 1 sits in column 1 / level 1.
"""
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

CARD_URL = "/api/v1/kanban_board/1/kanban_card/1/"


class KanbanCardUpdateTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_patch_edits_title_description_and_priority(self):
        response = self.client.patch(
            CARD_URL, {"title": "Edited", "description": "Words", "priority": 0}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        card = KanbanCard.objects.get(pk=1)
        self.assertEqual((card.title, card.description, card.priority), ("Edited", "Words", 0))
        self.assertEqual(response.data["priority"]["value"], 0)

    def test_patch_moves_the_card_and_returns_nested_column_and_level(self):
        response = self.client.patch(CARD_URL, {"kanban_column": 3, "kanban_level": 2}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["kanban_column"]["id"], 3)
        self.assertEqual(response.data["kanban_level"]["id"], 2)
        card = KanbanCard.objects.get(pk=1)
        self.assertEqual((card.kanban_column_id, card.kanban_level_id), (3, 2))

    def test_patch_pushes_displaced_cards_down(self):
        other = KanbanCard.objects.create(
            title="Other", sort_number=0, kanban_board_id=1, kanban_column_id=3, kanban_level_id=2,
            creation_user_id=1, change_user_id=1,
        )

        self.client.patch(CARD_URL, {"kanban_column": 3, "kanban_level": 2, "sort_number": 0}, format="json")

        other.refresh_from_db()
        self.assertEqual(KanbanCard.objects.get(pk=1).sort_number, 0)
        self.assertEqual(other.sort_number, 1)

    def test_patch_with_unknown_column_is_rejected(self):
        response = self.client.patch(CARD_URL, {"kanban_column": 9999}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(KanbanCard.objects.get(pk=1).kanban_column_id, 1)
