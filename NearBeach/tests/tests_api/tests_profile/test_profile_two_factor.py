"""Tests for /api/v1/profile/two_factor/ - enrolling, confirming and removing TOTP, email and recovery codes.

Fixture data: admin and team_leader exist; admin has an email address.
"""
from django.contrib.auth.models import User
from django.core import mail
from django_otp.oath import TOTP
from django_otp.plugins.otp_email.models import EmailDevice
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice

from NearBeach.models import AuditLog
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

BASE = "/api/v1/profile/two_factor/"
PASSWORD = "Test1234$"


def current_code(device):
    totp = TOTP(device.bin_key, device.step, device.t0, device.digits, device.drift)
    totp.time = __import__("time").time()
    return str(totp.token()).zfill(device.digits)


class ProfileTwoFactorTests(BaseApiClass, APITestCase):
    username = "admin"
    password = PASSWORD

    def _enrol_totp(self):
        self.client.post(BASE + "totp_begin/")
        device = TOTPDevice.objects.get(user__username="admin")
        return self.client.post(BASE + "totp_confirm/", {"code": current_code(device)}, format="json")

    def test_status_starts_empty(self):
        data = self.client.get(BASE).data

        self.assertEqual(data["methods"], [])
        self.assertEqual(data["recovery_codes_remaining"], 0)

    def test_totp_begin_returns_a_provisioning_uri_and_is_not_active_yet(self):
        response = self.client.post(BASE + "totp_begin/")

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["config_url"].startswith("otpauth://totp/"))
        self.assertTrue(response.data["qr_code"].startswith("data:image/svg+xml;base64,"))
        self.assertEqual(self.client.get(BASE).data["methods"], [])

    def test_totp_confirm_with_right_code_activates_it_and_is_audited(self):
        response = self._enrol_totp()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["methods"], ["totp"])
        audit = AuditLog.objects.get(object_type="user", object_id=User.objects.get(username="admin").pk)
        self.assertEqual(audit.changes["two_factor"], {"old": [], "new": ["totp"]})

    def test_totp_confirm_with_wrong_code_is_rejected(self):
        self.client.post(BASE + "totp_begin/")

        response = self.client.post(BASE + "totp_confirm/", {"code": "000000"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(TOTPDevice.objects.get(user__username="admin").confirmed)

    def test_confirm_without_begin_is_404(self):
        self.assertEqual(self.client.post(BASE + "totp_confirm/", {"code": "123456"}, format="json").status_code, 404)

    def test_begin_when_already_set_up_is_409(self):
        self._enrol_totp()

        self.assertEqual(self.client.post(BASE + "totp_begin/").status_code, 409)

    def test_email_enrol_sends_a_code_to_the_account_email_only(self):
        response = self.client.post(BASE + "email_begin/", {"email": "attacker@example.com"}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [User.objects.get(username="admin").email])

        device = EmailDevice.objects.get(user__username="admin")
        confirm = self.client.post(BASE + "email_confirm/", {"code": device.token}, format="json")
        self.assertEqual(confirm.status_code, 200)
        self.assertEqual(confirm.data["methods"], ["email"])

    def test_email_enrol_needs_an_email_address(self):
        User.objects.filter(username="admin").update(email="")

        self.assertEqual(self.client.post(BASE + "email_begin/").status_code, 400)

    def test_recovery_codes_need_a_second_factor_and_the_password(self):
        self.assertEqual(self.client.post(BASE + "recovery_codes/", {"current_password": PASSWORD}, format="json").status_code, 409)
        self._enrol_totp()

        self.assertEqual(self.client.post(BASE + "recovery_codes/", {"current_password": "bad"}, format="json").status_code, 400)
        response = self.client.post(BASE + "recovery_codes/", {"current_password": PASSWORD}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data["codes"]), 10)
        self.assertEqual(self.client.get(BASE).data["recovery_codes_remaining"], 10)
        # Never readable again
        self.assertNotIn("codes", self.client.get(BASE).data)

    def test_regenerating_replaces_the_old_codes(self):
        self._enrol_totp()
        first = self.client.post(BASE + "recovery_codes/", {"current_password": PASSWORD}, format="json").data["codes"]
        second = self.client.post(BASE + "recovery_codes/", {"current_password": PASSWORD}, format="json").data["codes"]

        self.assertEqual(self.client.get(BASE).data["recovery_codes_remaining"], 10)
        self.assertFalse(set(first) & set(second))

    def test_a_recovery_code_can_log_in_once(self):
        self._enrol_totp()
        code = self.client.post(BASE + "recovery_codes/", {"current_password": PASSWORD}, format="json").data["codes"][0]
        login = {"username": "admin", "password": PASSWORD, "otp_token": code}

        self.client.logout()
        first = self.client.post("/api/v1/authentication/", login, format="json")
        self.client.logout()
        second = self.client.post("/api/v1/authentication/", login, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 403)

    def test_disable_needs_the_password(self):
        self._enrol_totp()

        wrong = self.client.post(BASE + "disable/", {"method": "totp", "current_password": "bad"}, format="json")
        right = self.client.post(BASE + "disable/", {"method": "totp", "current_password": PASSWORD}, format="json")

        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(right.status_code, 200)
        self.assertEqual(right.data["methods"], [])

    def test_disabling_the_last_method_removes_recovery_codes(self):
        self._enrol_totp()
        self.client.post(BASE + "recovery_codes/", {"current_password": PASSWORD}, format="json")

        self.client.post(BASE + "disable/", {"method": "totp", "current_password": PASSWORD}, format="json")

        self.assertFalse(StaticDevice.objects.filter(user__username="admin").exists())

    def test_users_only_ever_touch_their_own_devices(self):
        other = User.objects.get(username="team_leader")
        TOTPDevice.objects.create(user=other, name="x", confirmed=True)

        self.client.post(BASE + "disable/", {"method": "totp", "current_password": PASSWORD}, format="json")

        self.assertTrue(TOTPDevice.objects.filter(user=other, confirmed=True).exists())
        self.assertEqual(self.client.get(BASE).data["methods"], [])
