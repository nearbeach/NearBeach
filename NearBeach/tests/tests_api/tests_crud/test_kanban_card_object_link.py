"""CRUD tests for linking a kanban card to a project, task, requirement or requirement item.

Fixture data: kanban board 1 has columns 1-5 and levels 1-2; projects 1 and 2, tasks 1 and 2 and requirements 1 and 2
exist (group 1 holds project 1, task 1 and requirement 1; group 2 holds the "2" objects). Requirement item 1 exists.
"""
from django.contrib.auth.models import User

from NearBeach.models import Project, RequirementItem
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.user import UserGroup
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

CARD_LIST_URL = "/api/v1/kanban_board/1/kanban_card/"


def body(**extra):
    return {"kanban_column": 1, "kanban_level": 1, **extra}


class KanbanCardObjectLinkTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_each_object_type_can_be_linked(self):
        item = RequirementItem.objects.filter(is_deleted=False).first()
        for field, pk in {"project": 1, "task": 1, "requirement": 1, "requirement_item": item.pk}.items():
            with self.subTest(field):
                response = self.client.post(CARD_LIST_URL, body(**{field: pk}), format="json")

                self.assertEqual(response.status_code, 201, response.data)
                card = KanbanCard.objects.get(pk=response.data["id"])
                self.assertEqual(getattr(card, f"{field}_id"), pk)

    def test_card_borrows_title_description_and_priority_from_the_object(self):
        project = Project.objects.get(pk=1)

        response = self.client.post(CARD_LIST_URL, body(project=1), format="json")

        card = KanbanCard.objects.get(pk=response.data["id"])
        self.assertEqual(
            (card.title, card.description, card.priority),
            (project.title, project.description, project.priority),
        )

    def test_a_given_title_is_kept(self):
        response = self.client.post(CARD_LIST_URL, body(project=1, title="Mine"), format="json")

        self.assertEqual(KanbanCard.objects.get(pk=response.data["id"]).title, "Mine")

    def test_response_nests_the_linked_object(self):
        response = self.client.post(CARD_LIST_URL, body(task=1), format="json")

        self.assertEqual(response.data["task"]["id"], 1)

    def test_two_objects_are_rejected_and_nothing_saved(self):
        before = KanbanCard.objects.count()

        response = self.client.post(CARD_LIST_URL, body(project=1, task=1), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(KanbanCard.objects.count(), before)

    def test_unknown_or_deleted_object_is_404(self):
        Project.objects.filter(pk=2).update(is_deleted=True)

        for pk in (9999, 2):
            with self.subTest(pk):
                response = self.client.post(CARD_LIST_URL, body(project=pk), format="json")

                self.assertEqual(response.status_code, 404)

    def test_the_same_object_cannot_be_on_the_board_twice(self):
        self.client.post(CARD_LIST_URL, body(project=1), format="json")
        before = KanbanCard.objects.count()

        response = self.client.post(CARD_LIST_URL, body(project=1), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(KanbanCard.objects.count(), before)

    def test_a_deleted_card_frees_the_object(self):
        first = self.client.post(CARD_LIST_URL, body(project=1), format="json")
        KanbanCard.objects.filter(pk=first.data["id"]).update(is_deleted=True)

        response = self.client.post(CARD_LIST_URL, body(project=1), format="json")

        self.assertEqual(response.status_code, 201)

    def test_user_without_group_access_to_the_object_is_forbidden(self):
        user = User.objects.get(username="admin")
        user.is_superuser = False
        user.save()
        # Admin is in group 1 only for this test; project 2 belongs to group 2
        UserGroup.objects.filter(username=user).exclude(group_id=1).update(is_deleted=True)
        ObjectAssignment.objects.filter(project_id=2, group_id=1).delete()
        before = KanbanCard.objects.count()

        response = self.client.post(CARD_LIST_URL, body(project=2), format="json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(KanbanCard.objects.count(), before)

    def test_card_without_a_link_still_needs_a_title(self):
        response = self.client.post(CARD_LIST_URL, body(), format="json")

        self.assertEqual(response.status_code, 400)
