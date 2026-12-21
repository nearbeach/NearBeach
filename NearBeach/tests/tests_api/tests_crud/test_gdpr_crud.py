"""GDPR wizard endpoints - behaviour. admin is a superuser. Fixture: organisation 1 with customers 1 and 2."""
from django.contrib.auth.models import User

from NearBeach.models.customer import Customer
from NearBeach.models.project import ListOfProjectStatus, Project
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

ROOT = "/api/v1/administration/gdpr"


class GdprApiTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_the_whole_wizard_for_a_customer(self):
        admin = User.objects.get(username="admin")
        customer = Customer.objects.get(pk=1)
        project = Project.objects.create(
            title=f"Call {customer.first_name} {customer.last_name}", organisation_id=customer.organisation_id,
            status=ListOfProjectStatus.objects.first(), change_user=admin, creation_user=admin,
        )

        found = self.client.get(f"{ROOT}/search/", {"type": "customer", "search": customer.last_name})
        self.assertEqual(found.status_code, 200)
        self.assertIn(customer.pk, [row["value"] for row in found.data])

        preview = self.client.get(f"{ROOT}/preview/", {"type": "customer", "id": customer.pk})
        self.assertIn(project.pk, [row["id"] for row in preview.data["user_action_required"]["project"]])

        erased = self.client.post(
            f"{ROOT}/erase/",
            {"type": "customer", "id": customer.pk, "confirmation": "Deleting customer", "project": [project.pk]},
            format="json",
        )

        self.assertEqual((erased.status_code, erased.data["overwritten"]), (200, 1))
        self.assertFalse(Customer.objects.filter(pk=customer.pk).exists())
        self.assertNotIn(customer.last_name, Project.objects.get(pk=project.pk).title)

    def test_an_object_the_review_did_not_offer_is_refused(self):
        response = self.client.post(
            f"{ROOT}/erase/",
            {"type": "customer", "id": 1, "confirmation": "Deleting customer", "project": [Project.objects.first().pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(Customer.objects.filter(pk=1).exists())

    def test_the_preview_is_a_get_that_never_changes_anything(self):
        before = Customer.objects.count()

        self.assertEqual(self.client.get(f"{ROOT}/preview/", {"type": "customer", "id": 1}).status_code, 200)
        self.assertEqual(self.client.post(f"{ROOT}/preview/", {"type": "customer", "id": 1}).status_code, 405)

        self.assertEqual(Customer.objects.count(), before)

    def test_an_organisation_is_erased_with_everything_in_it(self):
        response = self.client.post(
            f"{ROOT}/erase/", {"type": "organisation", "id": 1, "confirmation": "Deleting organisation"}, format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Project.objects.filter(organisation_id=1).exists())
        self.assertFalse(Customer.objects.filter(organisation_id=1).exists())

    def test_a_user_can_be_found_previewed_and_erased(self):
        target = User.objects.get(username="read_only_extra")

        found = self.client.get(f"{ROOT}/search/", {"type": "user", "search": "read_only_extra"})
        preview = self.client.get(f"{ROOT}/preview/", {"type": "user", "id": target.pk})
        erased = self.client.post(
            f"{ROOT}/erase/", {"type": "user", "id": target.pk, "confirmation": "Deleting user"}, format="json",
        )

        self.assertEqual([row["value"] for row in found.data], [target.pk])
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(erased.status_code, 200)
        self.assertFalse(User.objects.filter(pk=target.pk).exists())
        # They can no longer sign in
        self.client.logout()
        login = self.client.post(
            "/api/v1/authentication/", {"username": "read_only_extra", "password": "Test1234$", "otp_token": ""}, format="json",
        )
        self.assertEqual(login.status_code, 401)
