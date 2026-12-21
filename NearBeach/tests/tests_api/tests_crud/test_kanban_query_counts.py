"""Kanban endpoints must not run a query per row - the count stays flat however many rows come back"""
from django.db import connection
from django.test.utils import CaptureQueriesContext

from NearBeach.models import Project, Task
from NearBeach.models.kanban_board.kanban_board import KanbanBoard
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


class KanbanQueryCountTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def _count(self, url):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return len(queries), response

    def test_board_list_query_count_does_not_grow_with_rows(self):
        # First request warms the permission cache - later ones skip its queries
        self._count("/api/v1/kanban_board/")
        small, response = self._count("/api/v1/kanban_board/")
        self.assertGreater(len(response.data["results"]), 1)

        for board in KanbanBoard.objects.filter(is_deleted=False):
            board.pk = None
            board.title = f"{board.title} copy"
            board.save()
            ObjectAssignment.objects.create(
                kanban_board=board, group_id=2, creation_user_id=1, change_user_id=1,
            )
        # Adding group access clears the permission cache, so warm it again before counting
        self._count("/api/v1/kanban_board/")
        large, response = self._count("/api/v1/kanban_board/")

        self.assertGreater(len(response.data["results"]), 2)
        self.assertEqual(small, large)

    def test_board_retrieve_query_count_does_not_grow_with_cards(self):
        url = "/api/v1/kanban_board/2/"
        self._count(url)
        small, _ = self._count(url)

        project = Project.objects.filter(is_deleted=False).first()
        task = Task.objects.filter(is_deleted=False).first()
        for index in range(6):
            KanbanCard.objects.create(
                title=f"Extra {index}", sort_number=index + 1, kanban_board_id=2, kanban_column_id=6,
                kanban_level_id=3, project=project if index % 2 else None, task=task if not index % 2 else None,
                creation_user_id=1, change_user_id=1,
            )
        large, response = self._count(url)

        self.assertEqual(len(response.data["kanban_card"]), 7)
        self.assertEqual(small, large)
