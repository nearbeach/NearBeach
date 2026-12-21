"""Tests for PATCH /api/v1/user/setting/, which creates or updates the logged-in user's own setting.

Fixture data: kanban board 2 (QA team) is readable by admin and team_leader; both can log in with the shared test
password used throughout the role tests.
"""
from NearBeach.models import UserSetting
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/user/setting/"
BOARD_SETTING = {"setting_type": "KANBAN_BOARD", "object_id": 2, "setting_data": {"can_drag_cards": False}}


class UserSettingTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def setUp(self):
        super().setUp()
        self.existing = self._settings().count()

    @staticmethod
    def _settings(**filters):
        return UserSetting.objects.filter(username__username="admin", **filters)

    def test_first_patch_creates_the_setting(self):
        response = self.client.patch(URL, BOARD_SETTING, format="json")

        self.assertEqual(response.status_code, 200)
        setting = self._settings(setting_type="KANBAN_BOARD", object_id=2).get()
        self.assertEqual(setting.setting_data, {"can_drag_cards": False})

    def test_second_patch_updates_the_same_row(self):
        self.client.patch(URL, BOARD_SETTING, format="json")
        changed = {**BOARD_SETTING, "setting_data": {"can_drag_cards": True}}

        response = self.client.patch(URL, changed, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self._settings(setting_type="KANBAN_BOARD", object_id=2).count(), 1)
        self.assertEqual(self._settings(setting_type="KANBAN_BOARD").get().setting_data, {"can_drag_cards": True})

    def test_each_object_and_each_type_has_its_own_row(self):
        self.client.patch(URL, BOARD_SETTING, format="json")
        self.client.patch(URL, {**BOARD_SETTING, "object_id": 1}, format="json")
        self.client.patch(URL, {**BOARD_SETTING, "setting_type": "EDIT_KANBAN_BOARD"}, format="json")

        self.assertEqual(self._settings().count(), self.existing + 3)

    def test_a_setting_without_an_object_id_is_saved_and_updated_in_place(self):
        data = {"setting_type": "DASHBOARD", "setting_data": {"can_drag_cards": True}}
        self.client.patch(URL, data, format="json")
        self.client.patch(URL, {**data, "setting_data": {"can_drag_cards": False}}, format="json")

        setting = self._settings(setting_type="DASHBOARD").get()
        self.assertIsNone(setting.object_id)
        self.assertEqual(setting.setting_data, {"can_drag_cards": False})

    def test_level_settings_are_saved(self):
        data = {
            **BOARD_SETTING,
            "setting_data": {"can_drag_cards": True, "levels": [{"level_id": 3, "is_collapsed": True}, {"level_id": 4}]},
        }

        response = self.client.patch(URL, data, format="json")

        self.assertEqual(response.status_code, 200)
        saved = self._settings(setting_type="KANBAN_BOARD").get().setting_data
        self.assertEqual(
            saved["levels"], [{"level_id": 3, "is_collapsed": True}, {"level_id": 4, "is_collapsed": False}]
        )

    def test_it_only_touches_the_logged_in_users_setting(self):
        other = UserSetting.objects.create(
            username_id=2, setting_type="KANBAN_BOARD", object_id=2, setting_data={"can_drag_cards": True},
        )

        self.client.patch(URL, BOARD_SETTING, format="json")

        other.refresh_from_db()
        self.assertEqual(other.setting_data, {"can_drag_cards": True})
        self.assertEqual(UserSetting.objects.filter(setting_type="KANBAN_BOARD", object_id=2).count(), 2)

    def test_bad_input_is_rejected_and_nothing_is_saved(self):
        bad_inputs = {
            "no type": {"object_id": 2, "setting_data": {"can_drag_cards": True}},
            "unknown type": {**BOARD_SETTING, "setting_type": "NOPE"},
            "no data": {"setting_type": "KANBAN_BOARD", "object_id": 2},
            "data is not an object": {**BOARD_SETTING, "setting_data": "text"},
            "bad drag flag": {**BOARD_SETTING, "setting_data": {"can_drag_cards": "maybe"}},
            "level without an id": {**BOARD_SETTING, "setting_data": {"levels": [{"is_collapsed": True}]}},
            "object id is not a number": {**BOARD_SETTING, "object_id": "abc"},
        }

        for name, data in bad_inputs.items():
            with self.subTest(name):
                self.assertEqual(self.client.patch(URL, data, format="json").status_code, 400)

        self.assertEqual(self._settings().count(), self.existing)

    def test_only_patch_is_allowed(self):
        for method in ("get", "post", "put", "delete"):
            with self.subTest(method):
                self.assertEqual(getattr(self.client, method)(URL).status_code, 405)

    def test_board_retrieve_returns_only_the_callers_own_setting(self):
        UserSetting.objects.create(
            username_id=2, setting_type="KANBAN_BOARD", object_id=2, setting_data={"can_drag_cards": False},
        )

        response = self.client.get("/api/v1/kanban_board/2/")

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["user_setting"])

    def test_board_retrieve_returns_the_callers_own_setting(self):
        self.client.patch(URL, BOARD_SETTING, format="json")

        response = self.client.get("/api/v1/kanban_board/2/")

        self.assertEqual(response.data["user_setting"]["setting_data"]["can_drag_cards"], False)


class UserSettingNotLoggedInTests(BaseApiClass, APITestCase):
    def test_it_is_refused_and_saves_nothing(self):
        before = UserSetting.objects.count()

        response = self.client.patch(URL, BOARD_SETTING, format="json")

        self.assertIn(response.status_code, (302, 401, 403))
        self.assertEqual(UserSetting.objects.count(), before)
