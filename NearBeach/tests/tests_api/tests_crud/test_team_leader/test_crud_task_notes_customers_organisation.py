"""CRUD tests for the notes, customers and organisation of a task, run as the team leader.

Fixture data for task 2 ("Task - QA Team"):
 - notes 8, 15 and 16, all written by the team leader
 - customer 1 linked, customer 2 not
 - organisation 1 ("NearBeach Incorporate") whose customers are 1 and 2
"""

from django.conf import settings

from NearBeach.models.customer import Customer
from NearBeach.models.document.document import Document
from NearBeach.models.misc.note import ObjectNote
from NearBeach.models.object_assignment.customer_assignment import CustomerAssignment
from NearBeach.models.organisation import Organisation
from NearBeach.models.task import Task
from NearBeach.models.user import UserProfilePicture
from NearBeach.tests.tests_api.tests_crud.test_team_leader.test_crud_task import (
    QA_PROJECT_URL,
    TeamLeaderTaskBase,
)
from rest_framework.test import APITestCase

NOTES_URL = f"{QA_PROJECT_URL}notes/"
CUSTOMER_URL = f"{QA_PROJECT_URL}customer/"
ORGANISATION_URL = f"{QA_PROJECT_URL}organisation/"

LEADER_NOTES = [8, 15, 16]
OTHER_PROJECT_NOTE = 5  # task 1, written by admin


class TaskNoteBase(TeamLeaderTaskBase):
    def _admin_note(self, text="<p>Written by the admin</p>"):
        return ObjectNote.objects.create(task_id=2, note=text, creation_user=self.admin, change_user=self.admin)


class TaskNoteListTests(TaskNoteBase, APITestCase):
    def test_list_has_the_notes_of_the_task(self):
        response = self.client.get(NOTES_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(sorted(note["id"] for note in response.data), LEADER_NOTES)

    def test_note_rows_have_the_documented_fields(self):
        note = self.client.get(NOTES_URL).data[0]

        self.assertEqual(
            set(note),
            {
                "id", "note", "first_name", "last_name", "username", "profile_picture", "profile_picture_path",
                "date_modified", "can_edit",
            },
        )
        self.assertEqual((note["first_name"], note["last_name"]), ("Team", "Leader"))
        self.assertEqual(note["username"], self.leader.pk)

    def test_note_rows_link_to_the_authors_profile_picture(self):
        document = Document.objects.create(
            description="picture.jpg",
            document="private/picture.jpg",
            creation_user=self.leader,
            change_user=self.leader,
        )
        UserProfilePicture.objects.create(
            username=self.leader, document=document, creation_user=self.leader, change_user=self.leader
        )

        note = self.client.get(NOTES_URL).data[0]

        self.assertEqual(note["profile_picture"], str(document.key))
        self.assertEqual(note["profile_picture_path"], f"{settings.PRIVATE_MEDIA_URL}{document.key}/")

    def test_note_rows_without_a_profile_picture_have_no_path(self):
        note = self.client.get(NOTES_URL).data[0]

        self.assertIsNone(note["profile_picture_path"])

    def test_can_edit_is_only_true_for_the_users_own_notes(self):
        admin_note = self._admin_note()

        notes = {note["id"]: note for note in self.client.get(NOTES_URL).data}

        self.assertTrue(notes[8]["can_edit"])
        self.assertFalse(notes[admin_note.pk]["can_edit"])

    def test_list_leaves_out_other_tasks_and_deleted_notes(self):
        ObjectNote.objects.filter(pk=15).update(is_deleted=True)

        ids = [note["id"] for note in self.client.get(NOTES_URL).data]

        self.assertEqual(sorted(ids), [8, 16])
        self.assertNotIn(OTHER_PROJECT_NOTE, ids)

    def test_missing_task_is_not_found(self):
        self.assertEqual(self.client.get("/api/v1/task/9999/notes/").status_code, 404)


class TaskNoteCreateTests(TaskNoteBase, APITestCase):
    def _create(self, note="<p>A new note</p>"):
        return self.client.post(NOTES_URL, {"note": note}, format="json")

    def test_create_returns_the_note(self):
        response = self._create()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["note"], "<p>A new note</p>")
        self.assertEqual(response.data["username"], self.leader.pk)
        self.assertTrue(response.data["can_edit"])
        self.assertEqual((response.data["first_name"], response.data["last_name"]), ("Team", "Leader"))

    def test_create_saves_the_note_against_the_task(self):
        response = self._create()

        note = ObjectNote.objects.get(pk=response.data["id"])
        self.assertEqual(note.task_id, 2)
        self.assertEqual(note.note, "<p>A new note</p>")
        self.assertEqual(note.creation_user, self.leader)
        self.assertEqual(note.change_user, self.leader)
        self.assertFalse(note.is_deleted)

    def test_a_new_note_appears_in_the_list(self):
        created = self._create().data["id"]

        self.assertIn(created, [note["id"] for note in self.client.get(NOTES_URL).data])

    def test_create_does_not_touch_other_tasks(self):
        before = ObjectNote.objects.filter(task_id=1).count()

        self._create()

        self.assertEqual(ObjectNote.objects.filter(task_id=1).count(), before)

    def test_bad_notes_are_rejected_and_nothing_is_saved(self):
        bodies = {"missing": {}, "blank": {"note": ""}, "null": {"note": None}}
        before = ObjectNote.objects.count()

        for name, body in bodies.items():
            with self.subTest(name):
                response = self.client.post(NOTES_URL, body, format="json")
                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn("note", response.data)

        self.assertEqual(ObjectNote.objects.count(), before)

    def test_missing_task_is_not_found(self):
        self.assertEqual(self.client.post("/api/v1/task/9999/notes/", {"note": "x"}, format="json").status_code, 404)


class TaskNoteUpdateTests(TaskNoteBase, APITestCase):
    def _patch(self, note_id, body):
        return self.client.patch(f"{NOTES_URL}{note_id}/", body, format="json")

    def test_updating_own_note(self):
        response = self._patch(8, {"note": "<p>Edited</p>"})

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["id"], 8)
        self.assertEqual(response.data["note"], "<p>Edited</p>")
        self.assertEqual(ObjectNote.objects.get(pk=8).note, "<p>Edited</p>")

    def test_update_moves_date_modified_forward(self):
        before = ObjectNote.objects.get(pk=8).date_modified

        self._patch(8, {"note": "<p>Edited</p>"})

        self.assertGreater(ObjectNote.objects.get(pk=8).date_modified, before)

    def test_update_only_changes_that_note(self):
        before = {note.pk: note.note for note in ObjectNote.objects.exclude(pk=8)}

        self._patch(8, {"note": "<p>Edited</p>"})

        self.assertEqual({note.pk: note.note for note in ObjectNote.objects.exclude(pk=8)}, before)

    def test_a_note_written_by_someone_else_cannot_be_edited(self):
        note = self._admin_note()

        response = self._patch(note.pk, {"note": "<p>Hijacked</p>"})

        self.assertEqual(response.status_code, 400)
        note.refresh_from_db()
        self.assertEqual(note.note, "<p>Written by the admin</p>")
        self.assertEqual(note.change_user, self.admin)

    def test_bad_notes_are_rejected_and_change_nothing(self):
        original = ObjectNote.objects.get(pk=8).note

        for name, body in {"missing": {}, "blank": {"note": ""}}.items():
            with self.subTest(name):
                response = self._patch(8, body)
                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn("note", response.data)

        self.assertEqual(ObjectNote.objects.get(pk=8).note, original)

    def test_notes_that_do_not_exist_on_this_task_are_not_found(self):
        cases = {"missing": 9999, "other task": OTHER_PROJECT_NOTE}
        for name, note_id in cases.items():
            with self.subTest(name):
                self.assertEqual(self._patch(note_id, {"note": "x"}).status_code, 404)

        self.assertNotEqual(ObjectNote.objects.get(pk=OTHER_PROJECT_NOTE).note, "x")

    def test_a_deleted_note_is_not_found(self):
        ObjectNote.objects.filter(pk=8).update(is_deleted=True)

        self.assertEqual(self._patch(8, {"note": "x"}).status_code, 404)


class TaskNoteDeleteTests(TaskNoteBase, APITestCase):
    def test_deleting_own_note(self):
        response = self.client.delete(f"{NOTES_URL}8/")

        self.assertEqual(response.status_code, 204)

    def test_delete_is_a_soft_delete(self):
        self.client.delete(f"{NOTES_URL}8/")

        note = ObjectNote.objects.get(pk=8)
        self.assertTrue(note.is_deleted)
        self.assertEqual(note.change_user, self.leader)

    def test_a_deleted_note_leaves_the_list_and_the_others_stay(self):
        self.client.delete(f"{NOTES_URL}8/")

        self.assertEqual(sorted(note["id"] for note in self.client.get(NOTES_URL).data), [15, 16])

    def test_deleting_twice_is_not_found(self):
        self.client.delete(f"{NOTES_URL}8/")

        self.assertEqual(self.client.delete(f"{NOTES_URL}8/").status_code, 404)

    def test_a_note_written_by_someone_else_cannot_be_deleted(self):
        note = self._admin_note()

        response = self.client.delete(f"{NOTES_URL}{note.pk}/")

        self.assertEqual(response.status_code, 400)
        note.refresh_from_db()
        self.assertFalse(note.is_deleted)

    def test_notes_that_do_not_exist_on_this_task_are_not_found(self):
        for note_id in (9999, OTHER_PROJECT_NOTE):
            with self.subTest(note_id=note_id):
                self.assertEqual(self.client.delete(f"{NOTES_URL}{note_id}/").status_code, 404)

        self.assertFalse(ObjectNote.objects.get(pk=OTHER_PROJECT_NOTE).is_deleted)


class TaskCustomerTests(TeamLeaderTaskBase, APITestCase):
    def _add(self, customer_id):
        return self.client.post(CUSTOMER_URL, {"id": customer_id}, format="json")

    @staticmethod
    def _rows(customer_id, task_id=2):
        return CustomerAssignment.objects.filter(task_id=task_id, customer_id=customer_id)

    def _ids(self):
        return sorted(customer["id"] for customer in self.client.get(CUSTOMER_URL).data)

    # ---------- list ----------
    def test_list_has_the_linked_customers(self):
        response = self.client.get(CUSTOMER_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self._ids(), [1])
        self.assertTrue({"id", "first_name", "last_name", "email"} <= set(response.data[0]))

    def test_list_is_not_paginated(self):
        self.assertIsInstance(self.client.get(CUSTOMER_URL).data, list)

    def test_list_leaves_out_unlinked_customers(self):
        self.assertNotIn(2, self._ids())

    def test_list_missing_task_is_not_found(self):
        self.assertEqual(self.client.get("/api/v1/task/9999/customer/").status_code, 404)

    # ---------- link ----------
    def test_linking_returns_the_customer_list(self):
        response = self._add(2)

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(sorted(customer["id"] for customer in response.data), [1, 2])

    def test_linking_saves_the_assignment(self):
        self._add(2)

        row = self._rows(2).get()
        self.assertFalse(row.is_deleted)
        self.assertEqual(row.change_user, self.leader)

    def test_linking_does_not_touch_other_tasks(self):
        before = CustomerAssignment.objects.filter(task_id=1).count()

        self._add(2)

        self.assertEqual(CustomerAssignment.objects.filter(task_id=1).count(), before)

    def test_linking_the_same_customer_twice_still_lists_them_once(self):
        self._add(2)
        self.assertEqual(self._add(2).status_code, 201)

        self.assertEqual(self._ids(), [1, 2])

    def test_bad_customers_are_rejected_and_nothing_is_linked(self):
        Customer.objects.filter(pk=2).update(is_deleted=True)
        bodies = {"unknown": {"id": 9999}, "deleted": {"id": 2}, "missing": {}, "not a number": {"id": "abc"}}
        before = CustomerAssignment.objects.filter(task_id=2).count()

        for name, body in bodies.items():
            with self.subTest(name):
                # A customer that does not exist is a 404 - anything malformed is a 400
                expected = 404 if name in ("unknown", "deleted") else 400
                self.assertEqual(self.client.post(CUSTOMER_URL, body, format="json").status_code, expected)

        self.assertEqual(CustomerAssignment.objects.filter(task_id=2).count(), before)

    def test_linking_missing_task_is_not_found(self):
        self.assertEqual(self.client.post("/api/v1/task/9999/customer/", {"id": 2}, format="json").status_code, 404)

    # ---------- unlink ----------
    def test_unlinking_a_customer(self):
        response = self.client.delete(f"{CUSTOMER_URL}1/")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self._ids(), [])

    def test_unlinking_is_a_soft_delete(self):
        self.client.delete(f"{CUSTOMER_URL}1/")

        row = self._rows(1).get()
        self.assertTrue(row.is_deleted)
        self.assertEqual(row.change_user, self.leader)

    def test_unlinking_leaves_other_tasks_alone(self):
        self.client.delete(f"{CUSTOMER_URL}1/")

        self.assertFalse(self._rows(1, task_id=1).get().is_deleted)

    def test_unlinking_removes_every_link_when_a_customer_was_linked_twice(self):
        self._add(2)
        self._add(2)

        self.assertEqual(self.client.delete(f"{CUSTOMER_URL}2/").status_code, 204)

        self.assertEqual(self._ids(), [1])
        self.assertFalse(self._rows(2).filter(is_deleted=False).exists())

    def test_unlinking_a_customer_that_is_not_linked_is_rejected(self):
        self.assertEqual(self.client.delete(f"{CUSTOMER_URL}2/").status_code, 404)

    def test_unlinking_twice_is_rejected(self):
        self.client.delete(f"{CUSTOMER_URL}1/")

        self.assertEqual(self.client.delete(f"{CUSTOMER_URL}1/").status_code, 404)

    def test_a_customer_can_be_linked_again_after_unlinking(self):
        self.client.delete(f"{CUSTOMER_URL}1/")

        self.assertEqual(self._add(1).status_code, 201)
        self.assertEqual(self._ids(), [1])

    def test_unlinking_missing_task_is_not_found(self):
        self.assertEqual(self.client.delete("/api/v1/task/9999/customer/1/").status_code, 404)


class TaskOrganisationTests(TeamLeaderTaskBase, APITestCase):
    def setUp(self):
        super().setUp()
        self.second_org = Organisation.objects.create(
            name="Second Organisation", creation_user=self.admin, change_user=self.admin
        )

    def _set(self, organisation_id):
        return self.client.post(ORGANISATION_URL, {"id": organisation_id}, format="json")

    @staticmethod
    def _organisation_id():
        return Task.objects.get(pk=2).organisation_id

    # ---------- read ----------
    def test_get_has_the_organisation_its_customers_and_the_choices(self):
        response = self.client.get(ORGANISATION_URL)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["organisation"]["id"], 1)
        self.assertEqual([c["id"] for c in response.data["customers"]], [1])
        self.assertEqual(sorted(c["id"] for c in response.data["potential_customers"]), [1, 2])
        self.assertEqual(sorted(o["id"] for o in response.data["potential_organisations"]), [1, self.second_org.pk])

    def test_potential_organisations_are_sorted_by_name_and_skip_deleted(self):
        Organisation.objects.create(name="Deleted", is_deleted=True, creation_user=self.admin, change_user=self.admin)

        names = [o["name"] for o in self.client.get(ORGANISATION_URL).data["potential_organisations"]]

        self.assertEqual(names, ["NearBeach Incorporate", "Second Organisation"])

    def test_get_for_a_task_without_an_organisation(self):
        task = self._make_task("No organisation")

        response = self.client.get(f"/api/v1/task/{task.pk}/organisation/")

        self.assertEqual(response.status_code, 200, response.data)
        for key in ("organisation", "customers", "potential_customers"):
            self.assertIsNone(response.data[key])
        self.assertEqual(len(response.data["potential_organisations"]), 2)

    def test_get_missing_task_is_not_found(self):
        self.assertEqual(self.client.get("/api/v1/task/9999/organisation/").status_code, 404)

    # ---------- set ----------
    def test_setting_the_organisation(self):
        response = self._set(self.second_org.pk)

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["organisation"]["id"], self.second_org.pk)
        self.assertEqual(self._organisation_id(), self.second_org.pk)

    def test_setting_the_organisation_sends_back_its_customers(self):
        Customer.objects.filter(pk=2).update(organisation=self.second_org)

        response = self._set(self.second_org.pk)

        self.assertEqual([c["id"] for c in response.data["potential_customers"]], [2])

    def test_setting_the_organisation_does_not_change_other_tasks(self):
        self._set(self.second_org.pk)

        self.assertEqual(Task.objects.get(pk=1).organisation_id, 1)

    def test_the_new_organisation_shows_in_the_task(self):
        self._set(self.second_org.pk)

        self.assertEqual(self.client.get(QA_PROJECT_URL).data["organisation"]["id"], self.second_org.pk)

    def test_bad_organisations_are_rejected_and_nothing_changes(self):
        self.second_org.is_deleted = True
        self.second_org.save()
        bodies = {"unknown": {"id": 9999}, "deleted": {"id": self.second_org.pk}, "missing": {}, "not a number": {"id": "abc"}}

        for name, body in bodies.items():
            with self.subTest(name):
                # An organisation that does not exist is a 404 - anything malformed is a 400
                expected = 404 if name in ("unknown", "deleted") else 400
                self.assertEqual(self.client.post(ORGANISATION_URL, body, format="json").status_code, expected)

        self.assertEqual(self._organisation_id(), 1)

    def test_setting_on_a_missing_task_is_not_found(self):
        self.assertEqual(self.client.post("/api/v1/task/9999/organisation/", {"id": 1}, format="json").status_code, 404)

    # ---------- remove ----------
    def test_removing_the_organisation(self):
        response = self.client.delete(ORGANISATION_URL)

        self.assertEqual(response.status_code, 204)
        self.assertIsNone(self._organisation_id())

    def test_removing_the_organisation_records_who_did_it(self):
        self.client.delete(ORGANISATION_URL)

        self.assertEqual(Task.objects.get(pk=2).change_user, self.leader)

    def test_removing_the_organisation_keeps_the_linked_customers(self):
        self.client.delete(ORGANISATION_URL)

        self.assertEqual([c["id"] for c in self.client.get(CUSTOMER_URL).data], [1])

    def test_removing_the_organisation_does_not_change_other_tasks(self):
        self.client.delete(ORGANISATION_URL)

        self.assertEqual(Task.objects.get(pk=1).organisation_id, 1)

    def test_removing_when_there_is_no_organisation_still_succeeds(self):
        self.client.delete(ORGANISATION_URL)

        self.assertEqual(self.client.delete(ORGANISATION_URL).status_code, 204)

    def test_removing_from_a_missing_task_is_not_found(self):
        self.assertEqual(self.client.delete("/api/v1/task/9999/organisation/").status_code, 404)
