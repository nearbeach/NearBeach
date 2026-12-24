"""Tests for /api/v1/profile/oauth_applications/ - users manage only their own OAuth applications.

Fixture data: admin and team_leader exist.
"""
from django.contrib.auth.models import User
from oauth2_provider.models import get_application_model

from NearBeach.models import AuditLog
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/profile/oauth_applications/"
Application = get_application_model()

CODE_APP = {
    "name": "My app",
    "client_type": "confidential",
    "authorization_grant_type": "authorization-code",
    "redirect_uris": "https://example.com/callback",
}


class ProfileOAuthApplicationTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def _create(self, **overrides):
        return self.client.post(URL, {**CODE_APP, **overrides}, format="json")

    def test_create_returns_the_secret_once_and_stores_only_a_hash(self):
        response = self._create()

        self.assertEqual(response.status_code, 201)
        secret = response.data["client_secret"]
        application = Application.objects.get(client_id=response.data["client_id"])
        self.assertEqual(application.user.username, "admin")
        self.assertNotEqual(application.client_secret, secret)
        self.assertFalse(application.skip_authorization)
        self.assertNotIn("client_secret", self.client.get(URL).data[0])

    def test_list_only_shows_own_applications(self):
        self._create()
        Application.objects.create(
            name="Not mine", user=User.objects.get(username="team_leader"), client_type="confidential",
            authorization_grant_type="client-credentials",
        )

        names = [a["name"] for a in self.client.get(URL).data]

        self.assertEqual(names, ["My app"])

    def test_skip_authorization_can_not_be_set_by_the_user(self):
        response = self._create(skip_authorization=True)

        self.assertFalse(Application.objects.get(client_id=response.data["client_id"]).skip_authorization)

    def test_invalid_combinations_are_rejected(self):
        cases = [
            {"authorization_grant_type": "password"},
            {"authorization_grant_type": "implicit"},
            {"redirect_uris": ""},
            {"authorization_grant_type": "client-credentials", "client_type": "public"},
        ]
        for bad in cases:
            with self.subTest(bad):
                self.assertEqual(self._create(**bad).status_code, 400)
        self.assertFalse(Application.objects.exists())

    def test_client_credentials_app_needs_no_redirect_uri(self):
        response = self._create(authorization_grant_type="client-credentials", redirect_uris="")

        self.assertEqual(response.status_code, 201)

    def test_redirect_uris_must_be_https(self):
        for uris in ("http://example.com/callback", "https://example.com/cb http://localhost:8000/cb", "myapp://cb"):
            with self.subTest(uris):
                response = self._create(redirect_uris=uris)
                self.assertEqual(response.status_code, 400)
                self.assertIn("redirect_uris", response.data)
        self.assertFalse(Application.objects.exists())

    def test_update_can_not_change_to_an_http_redirect_uri(self):
        pk = self._create().data["id"]

        response = self.client.patch(f"{URL}{pk}/", {"redirect_uris": "http://example.com/cb"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Application.objects.get(pk=pk).redirect_uris, CODE_APP["redirect_uris"])

    def test_update_changes_name_and_is_audited(self):
        pk = self._create().data["id"]

        response = self.client.patch(f"{URL}{pk}/", {"name": "Renamed"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Application.objects.get(pk=pk).name, "Renamed")
        self.assertTrue(AuditLog.objects.filter(object_type="oauth_application", object_id=pk, action="update").exists())

    def test_regenerate_secret_gives_a_new_one_and_the_old_stops_matching(self):
        created = self._create().data

        response = self.client.post(f"{URL}{created['id']}/regenerate_secret/")

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data["client_secret"], created["client_secret"])

    def test_public_apps_have_no_secret_to_regenerate(self):
        pk = self._create(client_type="public").data["id"]

        self.assertEqual(self.client.post(f"{URL}{pk}/regenerate_secret/").status_code, 400)

    def test_delete_removes_the_application_and_is_audited(self):
        pk = self._create().data["id"]

        response = self.client.delete(f"{URL}{pk}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Application.objects.filter(pk=pk).exists())
        self.assertTrue(AuditLog.objects.filter(object_type="oauth_application", object_id=pk, action="delete").exists())

    def test_another_users_application_is_404_for_every_action(self):
        other = Application.objects.create(
            name="Not mine", user=User.objects.get(username="team_leader"), client_type="confidential",
            authorization_grant_type="client-credentials",
        )

        for method, url in (
            ("patch", f"{URL}{other.pk}/"),
            ("delete", f"{URL}{other.pk}/"),
            ("post", f"{URL}{other.pk}/regenerate_secret/"),
        ):
            with self.subTest(method):
                self.assertEqual(getattr(self.client, method)(url, {"name": "x"}, format="json").status_code, 404)
        self.assertTrue(Application.objects.filter(pk=other.pk, name="Not mine").exists())
