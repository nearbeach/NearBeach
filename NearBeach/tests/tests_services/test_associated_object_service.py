"""AssociatedObjectService called directly - the object lookups and the customer-belongs-to-organisation check.

Fixture data (NearBeach_basic_setup.json):
 - organisation 1 owns customers 1 and 2, projects 1-2, tasks 1-2 and requirements 1-2
 - admin can see all six objects through groups 1 and 2
 - no object is linked to a customer in the fixture, so the tests add the links
"""
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase

from NearBeach.models.customer import Customer
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.project import Project
from NearBeach.services.AssociatedObjectService import AssociatedObjectService


class AssociatedObjectServiceTests(TestCase):
    fixtures = ["NearBeach_basic_setup.json"]

    def setUp(self):
        self.request = SimpleNamespace(user=User.objects.get(username="admin"))

    @staticmethod
    def _link_to_customer(customer_id, **object_ids):
        ObjectAssignment.objects.create(
            customer_id=customer_id, change_user_id=1, creation_user_id=1, **object_ids
        )

    def _customer_objects(self, customer_id=1):
        service = AssociatedObjectService(destination="customer", location_id=customer_id, parent_id=1)
        return {(row["object_type"], row["id"]) for row in service.get_object_list(self.request)}

    def test_organisation_lookup_returns_every_visible_object(self):
        service = AssociatedObjectService(destination="organisation", location_id=1)

        results = service.get_object_list(self.request)

        self.assertEqual(
            {(row["object_type"], row["id"]) for row in results},
            {("project", 1), ("project", 2), ("task", 1), ("task", 2), ("requirement", 1), ("requirement", 2)},
        )

    def test_customer_with_no_links_has_no_objects(self):
        self.assertEqual(self._customer_objects(), set())

    def test_customer_lookup_returns_only_objects_linked_to_that_customer(self):
        self._link_to_customer(1, project_id=2)
        self._link_to_customer(1, task_id=1)
        self._link_to_customer(1, requirement_id=2)
        self._link_to_customer(2, project_id=1)

        self.assertEqual(self._customer_objects(1), {("project", 2), ("task", 1), ("requirement", 2)})
        self.assertEqual(self._customer_objects(2), {("project", 1)})

    def test_a_deleted_customer_link_is_ignored(self):
        self._link_to_customer(1, project_id=1)
        ObjectAssignment.objects.filter(customer_id=1).update(is_deleted=True)

        self.assertEqual(self._customer_objects(), set())

    def test_a_soft_deleted_object_linked_to_the_customer_is_left_out(self):
        self._link_to_customer(1, project_id=1)
        Project.objects.filter(pk=1).update(is_deleted=True)

        self.assertEqual(self._customer_objects(), set())

    def test_customer_exists_only_for_a_live_customer_of_that_organisation(self):
        cases = {
            "customer of the organisation": (1, 1, True),
            "unknown customer": (99, 1, False),
            "other organisation": (1, 2, False),
        }
        for name, (customer_id, organisation_id, expected) in cases.items():
            with self.subTest(name):
                service = AssociatedObjectService(
                    destination="customer", location_id=customer_id, parent_id=organisation_id,
                )
                self.assertIs(service.customer_exists(), expected)

    def test_a_deleted_customer_does_not_exist(self):
        Customer.objects.filter(pk=1).update(is_deleted=True)
        service = AssociatedObjectService(destination="customer", location_id=1, parent_id=1)

        self.assertFalse(service.customer_exists())

    def test_unused_service_methods_are_not_implemented(self):
        service = AssociatedObjectService(destination="organisation", location_id=1)

        for method in (service.create, service.delete, service.get_list, service.update):
            with self.subTest(method=method.__name__), self.assertRaises(NotImplementedError):
                method(self.request)
