"""Tests for GET/PATCH /api/v1/profile/ - the signed-in user's name, theme and read-only email.

Fixture data: users admin and team_leader exist; both log in with the shared test password.
"""
from django.contrib.auth.models import User

from NearBeach.models import AuditLog, UserSetting
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/profile/"


class ProfileDetailsTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_get_returns_own_details_with_default_light_theme(self):
        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "admin")
        self.assertEqual(response.data["theme"], "light")

    def test_patch_changes_names_and_writes_an_audit_row(self):
        response = self.client.patch(URL, {"first_name": "Ada", "last_name": "Lovelace"}, format="json")

        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="admin")
        self.assertEqual((user.first_name, user.last_name), ("Ada", "Lovelace"))
        audit = AuditLog.objects.get(object_type="user", object_id=user.pk)
        self.assertEqual(set(audit.changes), {"first_name", "last_name"})

    def test_email_can_not_be_changed(self):
        before = User.objects.get(username="admin").email

        response = self.client.patch(URL, {"email": "someone.else@example.com", "first_name": "Ada"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.get(username="admin").email, before)
        self.assertEqual(response.data["email"], before)

    def test_blank_or_overlong_names_are_rejected_and_nothing_saved(self):
        original = User.objects.get(username="admin").first_name
        for bad in ({"first_name": ""}, {"last_name": ""}, {"first_name": "x" * 151}):
            with self.subTest(bad):
                self.assertEqual(self.client.patch(URL, bad, format="json").status_code, 400)
        self.assertEqual(User.objects.get(username="admin").first_name, original)

    def test_theme_is_saved_once_and_returned_in_initial_data(self):
        self.client.patch(URL, {"theme": "dark"}, format="json")
        self.client.patch(URL, {"theme": "light"}, format="json")
        self.client.patch(URL, {"theme": "dark"}, format="json")

        self.assertEqual(self.client.get(URL).data["theme"], "dark")
        self.assertEqual(
            UserSetting.objects.filter(username__username="admin", setting_type="THEME").count(), 1
        )
        self.assertEqual(self.client.get("/api/v1/user/initial_data/").data["theme"], "dark")

    def test_unknown_theme_is_rejected(self):
        self.assertEqual(self.client.patch(URL, {"theme": "neon"}, format="json").status_code, 400)

    def test_no_op_patch_writes_no_audit_row(self):
        user = User.objects.get(username="admin")
        self.client.patch(URL, {"first_name": user.first_name}, format="json")

        self.assertFalse(AuditLog.objects.filter(object_type="user", object_id=user.pk).exists())

    def test_one_user_can_not_change_another_users_profile(self):
        other = User.objects.get(username="team_leader")
        before = other.first_name

        self.client.patch(URL, {"id": other.pk, "username": "team_leader", "first_name": "Mine"}, format="json")

        self.assertEqual(User.objects.get(username="team_leader").first_name, before)
        self.assertEqual(User.objects.get(username="admin").first_name, "Mine")
