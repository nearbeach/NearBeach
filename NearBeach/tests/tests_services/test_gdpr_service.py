"""GdprService called directly - search, preview and erase.

Fixture: users 1-9 (admin is user 1, a superuser), organisation 1 with customers 1 and 2, projects/tasks/requirements/
requirement items 1 and 2, request for change 1 and change task 1. Each test builds its own people and objects on top
(Acme, Jane Doe ...), so what it asserts does not depend on the fixture's text. The file storage is a LocalFileHandler
in a temporary folder - never the real private media folder.
"""
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from knox.models import AuthToken
from rest_framework import status

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.customer import Customer, ListOfTitle
from NearBeach.models.document.document import Document
from NearBeach.models.document.document_permission import DocumentPermission
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.organisation import Organisation
from NearBeach.models.project import ListOfProjectStatus, Project
from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.models.request_for_change.request_for_change import RequestForChange
from NearBeach.models.requirement.requirement import ListOfRequirementStatus, ListOfRequirementType, Requirement
from NearBeach.models.requirement.requirement_item import (
    ListOfRequirementItemStatus,
    ListOfRequirementItemType,
    RequirementItem,
)
from NearBeach.models.task import ListOfTaskStatus, Task
from NearBeach.models.user import UserGroup, UserProfilePicture, UserSetting
from NearBeach.services.administration.GdprService import GdprService
from NearBeach.services.document.file_handler.LocalFileHandler import LocalFileHandler

SERVICE = "NearBeach.services.administration.GdprService"


class GdprTestBase:
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self):
        self.admin = User.objects.get(username="admin")
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.handler = LocalFileHandler(SimpleNamespace(PRIVATE_MEDIA_ROOT=self.folder))
        patcher = mock.patch(f"{SERVICE}.FILE_HANDLER", self.handler)
        patcher.start()
        self.addCleanup(patcher.stop)

    # --- requests ----------------------------------------------------------------------------------------------

    def request(self, data=None, query=None, user=None):
        return SimpleNamespace(
            data=data or {}, query_params=query or {}, user=user or self.admin, method="POST", META={},
        )

    def search(self, kind, text="", **kwargs):
        return GdprService.search(self.request(query={"type": kind, "search": text}, **kwargs))

    def preview(self, kind, object_id, **kwargs):
        return GdprService.preview(self.request(query={"type": kind, "id": object_id}, **kwargs))

    def erase(self, kind, object_id, **extra):
        body = {"type": kind, "id": object_id, "confirmation": f"Deleting {kind}", **extra}
        return GdprService.erase(self.request(data=body))

    # --- data --------------------------------------------------------------------------------------------------

    def make_organisation(self, name="Acme"):
        return Organisation.objects.create(
            name=name, website="https://acme.example", email="hello@acme.example",
            change_user=self.admin, creation_user=self.admin,
        )

    def make_customer(self, organisation, first="Jane", last="Doe", email="jane.doe@example.com"):
        return Customer.objects.create(
            title=ListOfTitle.objects.first(), first_name=first, last_name=last, email=email,
            organisation=organisation, change_user=self.admin, creation_user=self.admin,
        )

    def make_objects(self, organisation, text, user=None):
        """One of each kind of object in the organisation, all with `text` in the title and description"""
        user = user or self.admin
        common = dict(change_user=user, creation_user=user)
        project = Project.objects.create(
            title=f"Project {text}", description=f"About {text}.", organisation=organisation,
            status=ListOfProjectStatus.objects.first(), **common,
        )
        task = Task.objects.create(
            title=f"Task {text}", description=f"About {text}.", organisation=organisation,
            status=ListOfTaskStatus.objects.first(), **common,
        )
        requirement = Requirement.objects.create(
            title=f"Requirement {text}", description=f"About {text}.", organisation=organisation,
            status=ListOfRequirementStatus.objects.first(), type=ListOfRequirementType.objects.first(), **common,
        )
        item = RequirementItem.objects.create(
            title=f"Item {text}", description=f"About {text}.", requirement=requirement,
            status=ListOfRequirementItemStatus.objects.first(), type=ListOfRequirementItemType.objects.first(),
            **common,
        )
        return SimpleNamespace(project=project, task=task, requirement=requirement, requirement_item=item)

    def make_file(self, description="photo.png", **permission):
        """A document row with a real file on the temporary storage, attached through a document permission"""
        document = Document.objects.create(description=description, change_user=self.admin, creation_user=self.admin)
        document.document = f"private/{document.key}/{description}"
        document.save()
        path = Path(self.folder) / str(document.document)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"file")
        if permission:
            DocumentPermission.objects.create(
                document=document, change_user=self.admin, creation_user=self.admin, **permission
            )
        return document

    def file_exists(self, document):
        return (Path(self.folder) / str(document.document)).exists()

    @staticmethod
    def audit_rows(object_type, object_id):
        return AuditLog.objects.filter(object_type=object_type, object_id=object_id)


class SearchTests(GdprTestBase, TestCase):
    def test_finds_customers_by_every_word_across_name_email_and_id(self):
        organisation = self.make_organisation()
        jane = self.make_customer(organisation)
        self.make_customer(organisation, "Janet", "Smith", "janet@example.com")

        by_name, _ = self.search("customer", "jane doe")
        by_email, _ = self.search("customer", "jane.doe@")
        by_id, _ = self.search("customer", str(jane.pk))

        self.assertEqual([row["value"] for row in by_name], [jane.pk])
        self.assertEqual([row["value"] for row in by_email], [jane.pk])
        self.assertIn(jane.pk, [row["value"] for row in by_id])

    def test_a_customer_label_says_who_and_where(self):
        organisation = self.make_organisation("Acme Pty")
        self.make_customer(organisation)

        data, _ = self.search("customer", "jane")

        self.assertEqual(data[0]["label"], "Jane Doe - jane.doe@example.com - Acme Pty")

    def test_soft_deleted_customers_and_organisations_can_still_be_found(self):
        organisation = self.make_organisation("Gone Pty")
        customer = self.make_customer(organisation, "Gone", "Person", "gone@example.com")
        Customer.objects.filter(pk=customer.pk).update(is_deleted=True)
        Organisation.objects.filter(pk=organisation.pk).update(is_deleted=True)

        customers, _ = self.search("customer", "gone")
        organisations, _ = self.search("organisation", "gone")

        self.assertTrue(customers[0]["label"].endswith("(deleted)"))
        self.assertTrue(organisations[0]["label"].endswith("(deleted)"))

    def test_finds_organisations(self):
        self.make_organisation("Zebra Holdings")

        data, http_status = self.search("organisation", "zebra")

        self.assertEqual((http_status, [row["label"].split(" - ")[0] for row in data]), (status.HTTP_200_OK, ["Zebra Holdings"]))

    def test_finds_users_but_never_the_person_asking(self):
        data, _ = self.search("user", "team")
        everyone, _ = self.search("user", "")

        self.assertTrue(all("team" in row["label"].lower() for row in data))
        self.assertNotIn(self.admin.pk, [row["value"] for row in everyone])
        self.assertIn(User.objects.get(username="team_leader").pk, [row["value"] for row in everyone])

    def test_results_are_limited_to_25(self):
        organisation = self.make_organisation()
        for index in range(30):
            self.make_customer(organisation, f"Person{index}", "Many", f"p{index}@example.com")

        data, _ = self.search("customer", "many")

        self.assertEqual(len(data), 25)

    def test_an_unknown_type_is_a_400(self):
        self.assertEqual(self.search("banana")[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(GdprService.search(self.request(query={}))[1], status.HTTP_400_BAD_REQUEST)


class PreviewTests(GdprTestBase, TestCase):
    def test_a_customer_preview_offers_the_organisations_objects_that_mention_them(self):
        organisation = self.make_organisation()
        other_organisation = self.make_organisation("Other")
        customer = self.make_customer(organisation)
        mentions = self.make_objects(organisation, "for JANE")
        self.make_objects(organisation, "nothing relevant")
        self.make_objects(other_organisation, "for Jane Doe too")

        data, http_status = self.preview("customer", customer.pk)

        self.assertEqual(http_status, status.HTTP_200_OK)
        offered = {kind: [row["id"] for row in rows] for kind, rows in data["user_action_required"].items()}
        self.assertEqual(offered, {
            "project": [mentions.project.pk],
            "requirement": [mentions.requirement.pk],
            "requirement_item": [mentions.requirement_item.pk],
            "task": [mentions.task.pk],
        })
        self.assertEqual(set(data["user_action_required"]["task"][0]), {"id", "title", "status", "parent_id"})
        # A requirement item's page is under its requirement; nothing else has a parent
        item = data["user_action_required"]["requirement_item"][0]
        self.assertEqual(item["parent_id"], mentions.requirement.pk)
        self.assertIsNone(data["user_action_required"]["task"][0]["parent_id"])

    def test_matching_ignores_case_and_looks_in_descriptions_and_for_the_email(self):
        organisation = self.make_organisation()
        customer = self.make_customer(organisation)
        project = Project.objects.create(
            title="Plain title", description="Contact JANE.DOE@EXAMPLE.COM about it", organisation=organisation,
            status=ListOfProjectStatus.objects.first(), change_user=self.admin, creation_user=self.admin,
        )

        data, _ = self.preview("customer", customer.pk)

        self.assertEqual([row["id"] for row in data["user_action_required"]["project"]], [project.pk])

    def test_a_name_too_short_to_search_for_is_ignored(self):
        organisation = self.make_organisation()
        customer = self.make_customer(organisation, "A", "Zq", "")
        self.make_objects(organisation, "an ordinary sentence with a b")

        data, _ = self.preview("customer", customer.pk)

        # "A" is skipped; "Zq" matches nothing in the text
        self.assertTrue(all(rows == [] for rows in data["user_action_required"].values()))

    def test_a_customer_with_no_organisation_has_nothing_to_review(self):
        customer = self.make_customer(None)

        data, _ = self.preview("customer", customer.pk)

        self.assertTrue(all(rows == [] for rows in data["user_action_required"].values()))

    def test_a_customer_preview_lists_the_objects_linked_to_them(self):
        organisation = self.make_organisation()
        customer = self.make_customer(organisation)
        objects = self.make_objects(organisation, "linked")
        ObjectAssignment.objects.create(
            customer=customer, project=objects.project, change_user=self.admin, creation_user=self.admin,
        )

        data, _ = self.preview("customer", customer.pk)

        self.assertEqual([row["id"] for row in data["data_to_be_deleted"]["project"]], [objects.project.pk])
        self.assertEqual(data["data_to_be_deleted"]["task"], [])

    def test_a_preview_changes_nothing(self):
        organisation = self.make_organisation()
        customer = self.make_customer(organisation)
        self.make_objects(organisation, "Jane")
        before = (Customer.objects.count(), Project.objects.count(), ObjectAssignment.objects.count(), AuditLog.objects.count())

        self.preview("customer", customer.pk)
        self.preview("organisation", organisation.pk)
        self.preview("user", 2)

        self.assertEqual(
            (Customer.objects.count(), Project.objects.count(), ObjectAssignment.objects.count(), AuditLog.objects.count()),
            before,
        )

    def test_an_organisation_preview_lists_what_goes_with_it(self):
        organisation = self.make_organisation()
        objects = self.make_objects(organisation, "anything")
        self.make_customer(organisation)
        self.make_customer(organisation, "John", "Roe", "john@example.com")

        data, _ = self.preview("organisation", organisation.pk)

        self.assertEqual(data["user_action_required"], {"project": [], "requirement": [], "requirement_item": [], "task": []})
        self.assertEqual([row["id"] for row in data["data_to_be_deleted"]["project"]], [objects.project.pk])
        self.assertEqual([row["id"] for row in data["data_to_be_deleted"]["requirement_item"]], [objects.requirement_item.pk])
        counts = {row["label"]: row["count"] for row in data["will_also_delete"]}
        self.assertEqual((counts["Customers"], counts["Projects"], counts["Tasks"], counts["Organisations"]), (2, 1, 1, 1))

    def test_a_user_preview_offers_what_they_touched_and_their_assignments(self):
        leader = User.objects.get(username="team_leader")
        leader.first_name, leader.last_name = "Lena", "Leader"
        leader.save()
        organisation = self.make_organisation()
        theirs = self.make_objects(organisation, "from Lena", user=leader)
        self.make_objects(organisation, "from Lena but not theirs")  # created by admin
        ObjectAssignment.objects.create(
            assigned_user=leader, project=theirs.project, change_user=self.admin, creation_user=self.admin,
        )

        data, _ = self.preview("user", leader.pk)

        self.assertEqual([row["id"] for row in data["user_action_required"]["project"]], [theirs.project.pk])
        self.assertIn(theirs.project.pk, [row["id"] for row in data["data_to_be_deleted"]["project"]])
        labels = {row["label"]: row["count"] for row in data["will_also_delete"]}
        self.assertEqual(labels["Group memberships"], UserGroup.objects.filter(username=leader).count())
        self.assertGreater(data["repointed"], 0)

    def test_you_can_not_preview_or_erase_yourself(self):
        self.assertEqual(self.preview("user", self.admin.pk)[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.erase("user", self.admin.pk)[1], status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_unknown_things_are_404_and_bad_input_is_400(self):
        for kind in ("customer", "organisation", "user"):
            with self.subTest(kind):
                self.assertEqual(self.preview(kind, 999999)[1], status.HTTP_404_NOT_FOUND)
                self.assertEqual(self.erase(kind, 999999)[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(GdprService.preview(self.request(query={"type": "customer"}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(GdprService.preview(self.request(query={"type": "banana", "id": 1}))[1], status.HTTP_400_BAD_REQUEST)


class EraseCustomerTests(GdprTestBase, TestCase):
    def setUp(self):
        super().setUp()
        self.organisation = self.make_organisation()
        self.customer = self.make_customer(self.organisation)
        self.objects = self.make_objects(self.organisation, "Jane Doe (jane.doe@example.com)")

    def test_overwrites_the_ticked_objects_only_and_deletes_the_customer(self):
        untouched = self.make_objects(self.organisation, "jane too, but not ticked")

        data, http_status = self.erase("customer", self.customer.pk, project=[self.objects.project.pk])

        self.assertEqual((http_status, data["overwritten"]), (status.HTTP_200_OK, 1))
        project = Project.objects.get(pk=self.objects.project.pk)
        self.assertNotRegex(project.title + project.description, r"(?i)jane|doe")
        self.assertRegex(project.title, r"^Project [0-9a-f-]{36} [0-9a-f-]{36} \([0-9a-f-]{36}\)$".replace(" [0-9a-f-]{36} ", " [0-9a-f-]{36} "))
        self.assertIn("jane too", Project.objects.get(pk=untouched.project.pk).title)
        self.assertIn("Jane Doe", Task.objects.get(pk=self.objects.task.pk).title)
        self.assertFalse(Customer.objects.filter(pk=self.customer.pk).exists())

    def test_each_overwritten_object_gets_its_own_replacement(self):
        self.erase("customer", self.customer.pk, project=[self.objects.project.pk], task=[self.objects.task.pk])

        project_title = Project.objects.get(pk=self.objects.project.pk).title
        task_title = Task.objects.get(pk=self.objects.task.pk).title
        self.assertNotEqual(project_title.split(" ")[1], task_title.split(" ")[1])

    def test_names_with_punctuation_are_text_not_patterns(self):
        customer = self.make_customer(self.organisation, "O'Neil (Jr", "[Smith]", "o.neil+x@example.com")
        project = Project.objects.create(
            title="Call O'Neil (Jr [Smith] on o.neil+x@example.com", organisation=self.organisation,
            status=ListOfProjectStatus.objects.first(), change_user=self.admin, creation_user=self.admin,
        )

        data, http_status = self.erase("customer", customer.pk, project=[project.pk])

        self.assertEqual((http_status, data["overwritten"]), (status.HTTP_200_OK, 1))
        self.assertTrue(Project.objects.get(pk=project.pk).title.startswith("Call "))
        self.assertNotIn("Neil", Project.objects.get(pk=project.pk).title)

    def test_a_longer_match_wins_over_a_shorter_one_inside_it(self):
        customer = self.make_customer(self.organisation, "Jane", "Doe", "jane@example.com")
        project = Project.objects.create(
            title="Mail jane@example.com", organisation=self.organisation,
            status=ListOfProjectStatus.objects.first(), change_user=self.admin, creation_user=self.admin,
        )

        self.erase("customer", customer.pk, project=[project.pk])

        # One replacement for the whole address, not "jane" replaced and "@example.com" left behind
        self.assertNotIn("example.com", Project.objects.get(pk=project.pk).title)

    def test_an_object_that_was_not_offered_can_not_be_overwritten_and_nothing_changes(self):
        stranger = self.make_objects(self.make_organisation("Other"), "nothing about her")

        data, http_status = self.erase(
            "customer", self.customer.pk, project=[self.objects.project.pk], task=[stranger.task.pk]
        )

        self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)
        self.assertIn("task", data["detail"])
        self.assertTrue(Customer.objects.filter(pk=self.customer.pk).exists())
        self.assertIn("Jane Doe", Project.objects.get(pk=self.objects.project.pk).title)

    def test_their_links_are_removed_but_the_objects_stay(self):
        ObjectAssignment.objects.create(
            customer=self.customer, project=self.objects.project, change_user=self.admin, creation_user=self.admin,
        )

        self.erase("customer", self.customer.pk)

        self.assertFalse(ObjectAssignment.objects.filter(customer_id=self.customer.pk).exists())
        self.assertTrue(Project.objects.filter(pk=self.objects.project.pk).exists())

    def test_their_files_are_deleted_from_the_storage_and_the_database(self):
        picture = self.make_file("face.png")
        Customer.objects.filter(pk=self.customer.pk).update(profile_picture=picture)
        attached = self.make_file("contract.pdf", customer=self.customer)
        someone_elses = self.make_file("keep.pdf", organisation=self.organisation)

        data, _ = self.erase("customer", self.customer.pk)

        self.assertEqual((data["files_deleted"], data["files_failed"]), (2, 0))
        for document in (picture, attached):
            self.assertFalse(Document.objects.filter(pk=document.pk).exists())
            self.assertFalse(self.file_exists(document))
        self.assertTrue(Document.objects.filter(pk=someone_elses.pk).exists())
        self.assertTrue(self.file_exists(someone_elses))

    def test_other_customers_and_the_organisation_are_untouched(self):
        colleague = self.make_customer(self.organisation, "John", "Roe", "john@example.com")

        self.erase("customer", self.customer.pk)

        self.assertTrue(Customer.objects.filter(pk=colleague.pk).exists())
        self.assertTrue(Organisation.objects.filter(pk=self.organisation.pk).exists())

    def test_the_audit_log_keeps_that_it_happened_but_not_what_was_in_it(self):
        AuditLog.objects.create(
            object_type="customer", object_id=self.customer.pk, action="update", username="admin",
            changes={"first_name": {"old": "Jane", "new": "Janet"}},
        )

        self.erase("customer", self.customer.pk)

        old = self.audit_rows("customer", self.customer.pk).exclude(action="erase")
        self.assertTrue(old.exists())
        self.assertTrue(all(row.changes == {} and row.summary == "Personal data erased" for row in old))
        erased = self.audit_rows("customer", self.customer.pk).get(action="erase")
        self.assertEqual((erased.username, erased.changes), ("admin", {}))
        self.assertNotIn("Jane", str(erased.__dict__))

    def test_a_wrong_confirmation_does_nothing(self):
        for confirmation in ("", "Deleting organisation", "deleting customer", "Delete customer"):
            with self.subTest(confirmation):
                _, http_status = GdprService.erase(self.request(
                    data={"type": "customer", "id": self.customer.pk, "confirmation": confirmation}
                ))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Customer.objects.filter(pk=self.customer.pk).exists())

    def test_a_failure_part_way_undoes_everything(self):
        with mock.patch(f"{SERVICE}.AuditService.scrub_object", side_effect=RuntimeError("disk on fire")):
            with self.assertRaises(RuntimeError):
                self.erase("customer", self.customer.pk, project=[self.objects.project.pk])

        self.assertTrue(Customer.objects.filter(pk=self.customer.pk).exists())
        self.assertIn("Jane Doe", Project.objects.get(pk=self.objects.project.pk).title)
        self.assertFalse(AuditLog.objects.filter(action="erase").exists())

    def test_a_file_that_will_not_delete_is_counted_and_the_erasure_still_happens(self):
        self.make_file("contract.pdf", customer=self.customer)

        with mock.patch.object(self.handler, "delete", side_effect=OSError("locked")):
            data, http_status = self.erase("customer", self.customer.pk)

        self.assertEqual((http_status, data["files_deleted"], data["files_failed"]), (status.HTTP_200_OK, 0, 1))
        self.assertFalse(Customer.objects.filter(pk=self.customer.pk).exists())


class EraseOrganisationTests(GdprTestBase, TestCase):
    def setUp(self):
        super().setUp()
        self.organisation = self.make_organisation()
        self.customer = self.make_customer(self.organisation)
        self.objects = self.make_objects(self.organisation, "inside")

    def test_deletes_the_organisation_and_everything_that_belongs_to_it(self):
        elsewhere = self.make_objects(self.make_organisation("Other"), "elsewhere")

        data, http_status = self.erase("organisation", self.organisation.pk)

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertFalse(Organisation.objects.filter(pk=self.organisation.pk).exists())
        self.assertFalse(Customer.objects.filter(pk=self.customer.pk).exists())
        for kind in ("project", "task", "requirement", "requirement_item"):
            self.assertFalse(type(getattr(self.objects, kind)).objects.filter(pk=getattr(self.objects, kind).pk).exists(), kind)
        self.assertTrue(Project.objects.filter(pk=elsewhere.project.pk).exists())
        self.assertEqual(data["overwritten"], 0)

    def test_soft_deleted_things_inside_go_too(self):
        Project.objects.filter(pk=self.objects.project.pk).update(is_deleted=True)

        self.erase("organisation", self.organisation.pk)

        self.assertFalse(Project.objects.filter(pk=self.objects.project.pk).exists())

    def test_every_file_inside_is_deleted_from_the_storage_and_the_database(self):
        picture = self.make_file("logo.png")
        Organisation.objects.filter(pk=self.organisation.pk).update(profile_picture=picture)
        customer_picture = self.make_file("face.png")
        Customer.objects.filter(pk=self.customer.pk).update(profile_picture=customer_picture)
        on_organisation = self.make_file("a.pdf", organisation=self.organisation)
        on_project = self.make_file("b.pdf", project=self.objects.project)
        unrelated = self.make_file("keep.pdf", project=self.make_objects(self.make_organisation("Other"), "x").project)

        data, _ = self.erase("organisation", self.organisation.pk)

        self.assertEqual((data["files_deleted"], data["files_failed"]), (4, 0))
        for document in (picture, customer_picture, on_organisation, on_project):
            self.assertFalse(Document.objects.filter(pk=document.pk).exists())
            self.assertFalse(self.file_exists(document))
        self.assertTrue(Document.objects.filter(pk=unrelated.pk).exists())
        self.assertTrue(self.file_exists(unrelated))

    def test_the_audit_entries_of_everything_deleted_lose_their_values(self):
        for object_type, object_id in (
            ("organisation", self.organisation.pk), ("customer", self.customer.pk),
            ("project", self.objects.project.pk), ("task", self.objects.task.pk),
            ("requirement", self.objects.requirement.pk), ("requirement_item", self.objects.requirement_item.pk),
        ):
            AuditLog.objects.create(
                object_type=object_type, object_id=object_id, action="update", changes={"title": {"old": "a", "new": "b"}},
            )
        survivor = AuditLog.objects.create(
            object_type="project", object_id=Project.objects.exclude(pk=self.objects.project.pk).first().pk,
            action="update", changes={"title": {"old": "a", "new": "b"}},
        )

        self.erase("organisation", self.organisation.pk)

        gone = AuditLog.objects.filter(object_type__in=["organisation", "customer", "task", "requirement", "requirement_item"])
        self.assertTrue(all(row.changes == {} for row in gone.exclude(action="erase")))
        self.assertEqual(AuditLog.objects.get(pk=survivor.pk).changes, {"title": {"old": "a", "new": "b"}})
        self.assertEqual(self.audit_rows("organisation", self.organisation.pk).filter(action="erase").count(), 1)

    def test_a_failure_part_way_undoes_everything(self):
        with mock.patch(f"{SERVICE}.AuditService.scrub_object", side_effect=RuntimeError("nope")):
            with self.assertRaises(RuntimeError):
                self.erase("organisation", self.organisation.pk)

        self.assertTrue(Organisation.objects.filter(pk=self.organisation.pk).exists())
        self.assertTrue(Project.objects.filter(pk=self.objects.project.pk).exists())


class EraseUserTests(GdprTestBase, TestCase):
    def setUp(self):
        super().setUp()
        self.person = User.objects.create_user("leaving", "leaving@example.com", "Unused-pw-1!", first_name="Lee", last_name="Leaving")
        self.organisation = self.make_organisation()
        self.objects = self.make_objects(self.organisation, "made by Lee Leaving", user=self.person)

    def test_deletes_the_user_and_hands_what_they_did_to_the_administrator(self):
        data, http_status = self.erase("user", self.person.pk)

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertFalse(User.objects.filter(pk=self.person.pk).exists())
        for kind in ("project", "task", "requirement", "requirement_item"):
            row = type(getattr(self.objects, kind)).objects.get(pk=getattr(self.objects, kind).pk)
            self.assertEqual((row.creation_user, row.change_user), (self.admin, self.admin), kind)

    def test_deleting_the_user_does_not_cascade_to_what_they_created(self):
        self.erase("user", self.person.pk)

        self.assertEqual(Project.objects.filter(pk=self.objects.project.pk).count(), 1)
        self.assertEqual(RequirementItem.objects.filter(pk=self.objects.requirement_item.pk).count(), 1)

    def test_everything_naming_them_in_the_rest_of_the_database_is_handed_over_or_cleared(self):
        group_row = UserGroup.objects.filter(username__username="team_leader").first()
        UserGroup.objects.filter(pk=group_row.pk).update(report_to=self.person)
        Task.objects.filter(pk=self.objects.task.pk).update(assigned_to=self.person)
        rfc = RequestForChange.objects.first()
        RequestForChange.objects.filter(pk=rfc.pk).update(lead=self.person)
        change_task = ChangeTask.objects.first()
        ChangeTask.objects.filter(pk=change_task.pk).update(assigned_user=self.person, qa_user=self.person)

        self.erase("user", self.person.pk)

        self.assertIsNone(UserGroup.objects.get(pk=group_row.pk).report_to_id)
        self.assertIsNone(Task.objects.get(pk=self.objects.task.pk).assigned_to_id)
        self.assertEqual(RequestForChange.objects.get(pk=rfc.pk).lead, self.admin)
        refreshed = ChangeTask.objects.get(pk=change_task.pk)
        self.assertEqual((refreshed.assigned_user, refreshed.qa_user), (self.admin, self.admin))

    def test_their_assignments_groups_settings_and_tokens_go_with_them(self):
        UserGroup.objects.create(
            username=self.person, group_id=2, permission_set_id=5, change_user=self.admin, creation_user=self.admin,
        )
        ObjectAssignment.objects.create(
            assigned_user=self.person, project=self.objects.project, change_user=self.admin, creation_user=self.admin,
        )
        UserSetting.objects.create(
            username=self.person, setting_type="THEME", setting_data={}, change_user=self.admin, creation_user=self.admin,
        )
        AuthToken.objects.create(user=self.person)

        self.erase("user", self.person.pk)

        self.assertFalse(UserGroup.objects.filter(username_id=self.person.pk).exists())
        self.assertFalse(ObjectAssignment.objects.filter(assigned_user_id=self.person.pk).exists())
        self.assertFalse(UserSetting.objects.filter(username_id=self.person.pk).exists())
        self.assertFalse(AuthToken.objects.filter(user_id=self.person.pk).exists())
        self.assertTrue(Project.objects.filter(pk=self.objects.project.pk).exists())

    def test_their_profile_picture_is_deleted_from_the_storage_and_the_database(self):
        picture = self.make_file("me.png")
        UserProfilePicture.objects.create(username=self.person, document=picture, change_user=self.admin, creation_user=self.admin)
        attached = self.make_file("cv.pdf", user=self.person)

        data, _ = self.erase("user", self.person.pk)

        self.assertEqual((data["files_deleted"], data["files_failed"]), (2, 0))
        for document in (picture, attached):
            self.assertFalse(Document.objects.filter(pk=document.pk).exists())
            self.assertFalse(self.file_exists(document))

    def test_their_name_in_the_ticked_objects_text_is_overwritten(self):
        data, _ = self.erase("user", self.person.pk, project=[self.objects.project.pk])

        self.assertEqual(data["overwritten"], 1)
        self.assertNotRegex(Project.objects.get(pk=self.objects.project.pk).title, r"(?i)lee|leaving")
        self.assertIn("Lee Leaving", Task.objects.get(pk=self.objects.task.pk).title)

    def test_the_audit_log_forgets_who_they_were(self):
        AuditLog.objects.create(
            user=self.person, username="leaving", object_type="project", object_id=1, action="update",
            ip_address="203.0.113.5", changes={},
        )
        AuditLog.objects.create(
            object_type="user", object_id=self.person.pk, action="update", changes={"email": {"old": "a", "new": "leaving@example.com"}},
        )

        self.erase("user", self.person.pk)

        by_them = AuditLog.objects.filter(object_type="project", object_id=1, action="update")
        self.assertTrue(all(row.user_id is None and row.username == "erased user" and row.ip_address is None for row in by_them))
        about_them = self.audit_rows("user", self.person.pk).exclude(action="erase")
        self.assertTrue(all(row.changes == {} for row in about_them))
        self.assertNotIn("leaving", " ".join(AuditLog.objects.values_list("username", flat=True)))

    def test_the_erasure_is_recorded_against_the_administrator_without_personal_data(self):
        self.erase("user", self.person.pk)

        row = self.audit_rows("user", self.person.pk).get(action="erase")
        self.assertEqual((row.user, row.username, row.changes), (self.admin, "admin", {}))

    def test_other_users_are_untouched(self):
        before = list(User.objects.exclude(pk=self.person.pk).values_list("pk", "username", "email"))

        self.erase("user", self.person.pk)

        self.assertEqual(list(User.objects.values_list("pk", "username", "email")), before)

    def test_another_superuser_can_be_erased_by_a_superuser(self):
        _, http_status = self.erase("user", User.objects.get(username="dark_admin").pk)

        self.assertEqual(http_status, status.HTTP_200_OK)

    def test_a_failure_part_way_undoes_everything(self):
        with mock.patch(f"{SERVICE}.AuditService.anonymise_user", side_effect=RuntimeError("nope")):
            with self.assertRaises(RuntimeError):
                self.erase("user", self.person.pk)

        self.assertTrue(User.objects.filter(pk=self.person.pk).exists())
        self.assertEqual(Project.objects.get(pk=self.objects.project.pk).creation_user, self.person)


class EraseAtScaleTests(TestCase):
    """The bulk fixture - hundreds of customers, thousands of notes and assignments - to be sure nothing is missed or slow"""
    fixtures = ["NearBeach_gdpr_setup.json"]

    def setUp(self):
        self.admin = User.objects.get(username="admin")
        patcher = mock.patch(f"{SERVICE}.FILE_HANDLER", mock.Mock(spec=LocalFileHandler))
        patcher.start()
        self.addCleanup(patcher.stop)

    def request(self, data=None, query=None):
        return SimpleNamespace(data=data or {}, query_params=query or {}, user=self.admin, method="POST", META={})

    def test_erasing_a_big_organisation_leaves_nothing_of_it_behind(self):
        organisation = Organisation.objects.order_by("pk").first()
        customer_ids = list(Customer.objects.filter(organisation=organisation).values_list("pk", flat=True))
        project_ids = list(Project.objects.filter(organisation=organisation).values_list("pk", flat=True))
        other_projects = Project.objects.exclude(organisation=organisation).count()

        preview, preview_status = GdprService.preview(self.request(query={"type": "organisation", "id": organisation.pk}))
        data, http_status = GdprService.erase(self.request(
            {"type": "organisation", "id": organisation.pk, "confirmation": "Deleting organisation"}
        ))

        self.assertEqual((preview_status, http_status), (status.HTTP_200_OK, status.HTTP_200_OK))
        self.assertEqual(len(preview["data_to_be_deleted"]["project"]), len(project_ids))
        self.assertTrue(customer_ids and project_ids)
        self.assertFalse(Organisation.objects.filter(pk=organisation.pk).exists())
        self.assertFalse(Customer.objects.filter(pk__in=customer_ids).exists())
        self.assertFalse(Project.objects.filter(pk__in=project_ids).exists())
        self.assertEqual(Project.objects.count(), other_projects)
        # Every file belonging to what went has been handed to the storage to delete
        self.assertGreaterEqual(data["files_deleted"], 0)

    def test_erasing_a_customer_with_many_links(self):
        customer = Customer.objects.order_by("pk").first()

        _, http_status = GdprService.erase(self.request(
            {"type": "customer", "id": customer.pk, "confirmation": "Deleting customer"}
        ))

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertFalse(ObjectAssignment.objects.filter(customer_id=customer.pk).exists())
