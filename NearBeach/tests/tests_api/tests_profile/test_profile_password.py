"""Tests for POST /api/v1/profile/password/ - needs the current password, ends API tokens, keeps the session."""
from django.contrib.auth.models import User
from knox.models import get_token_model

from NearBeach.models import AuditLog
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/profile/password/"
NEW_PASSWORD = "Brand-new-Pass-9876!"


class ProfilePasswordTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_correct_current_password_changes_it_and_keeps_the_session(self):
        response = self.client.post(URL, {"current_password": self.password, "new_password": NEW_PASSWORD}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.get(username="admin").check_password(NEW_PASSWORD))
        self.assertEqual(self.client.get("/api/v1/profile/").status_code, 200)

    def test_wrong_current_password_changes_nothing(self):
        response = self.client.post(URL, {"current_password": "nope", "new_password": NEW_PASSWORD}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("current_password", response.data)
        self.assertTrue(User.objects.get(username="admin").check_password(self.password))

    def test_weak_new_password_is_rejected(self):
        for weak in ("short", "12345678"):
            with self.subTest(weak):
                response = self.client.post(URL, {"current_password": self.password, "new_password": weak}, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertTrue(User.objects.get(username="admin").check_password(self.password))

    def test_missing_fields_are_rejected(self):
        self.assertEqual(self.client.post(URL, {}, format="json").status_code, 400)

    def test_api_tokens_are_revoked(self):
        user = User.objects.get(username="admin")
        get_token_model().objects.create(user=user, change_user=user)

        self.client.post(URL, {"current_password": self.password, "new_password": NEW_PASSWORD}, format="json")

        self.assertFalse(get_token_model().objects.filter(user=user).exists())

    def test_audit_row_never_contains_the_password(self):
        self.client.post(URL, {"current_password": self.password, "new_password": NEW_PASSWORD}, format="json")

        audit = AuditLog.objects.get(object_type="user", object_id=User.objects.get(username="admin").pk)
        self.assertEqual(audit.changes["password"], {"old": "***", "new": "***"})
        self.assertNotIn(NEW_PASSWORD, str(audit.changes))
