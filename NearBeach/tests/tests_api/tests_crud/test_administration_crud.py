"""Administration endpoints - behaviour and the administration levels.

Fixture: users 1-9 (admin is 1), groups 1-4, permission sets 1-7 (1 is the Administration set), usergroup rows 1-9.
The level tests make a non-superuser who holds exactly one administration level; the rest use `admin` (a superuser).
"""
from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext

from NearBeach.models.permission.permission_set import PermissionSet
from NearBeach.models.user import UserGroup
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

PASSWORD = "Admin-Crud-Pw-5731!"
ROOT = "/api/v1/administration"

CREATE_PERMISSION_SET = "administration_create_permission_set"
CREATE_GROUP = "administration_create_group"
CREATE_USER = "administration_create_user"
ASSIGN = "administration_assign_user_to_group"


def make_delegate(admin, **levels):
    """
    A non-superuser in QA Team whose permission set holds the given administration levels.

    Each call makes a new user: deleting one would cascade to everything they changed (`change_user` cascades).
    """
    number = User.objects.filter(username__startswith="delegate").count()
    user = User.objects.create_user(f"delegate{number}", "delegate@example.com", PASSWORD)
    permission_set = PermissionSet.objects.create(
        name=f"Delegate {number}", change_user=admin, creation_user=admin, **levels
    )
    UserGroup.objects.create(
        username=user, group_id=2, permission_set=permission_set, change_user=admin, creation_user=admin
    )
    return user


class AdministrationLevelTests(BaseApiClass, APITestCase):
    """What each level of each administration field allows: 1 view, 2 edit, 3 create, 4 delete"""

    def check_levels(self, field, resource, create_body, update_body, delete_url_for):
        admin = User.objects.get(username="admin")
        for level in range(5):
            with self.subTest(field=field, level=level):
                self.client.force_login(make_delegate(admin, **{field: level}))

                def expected(minimum, allowed=200):
                    return allowed if level >= minimum else 403

                self.assertEqual(self.client.get(f"{ROOT}/{resource}/").status_code, expected(1))
                self.assertEqual(self.client.get(f"{ROOT}/{resource}/3/").status_code, expected(1))
                self.assertEqual(
                    self.client.patch(f"{ROOT}/{resource}/3/", update_body, format="json").status_code, expected(2)
                )
                self.assertEqual(
                    self.client.post(f"{ROOT}/{resource}/", create_body(level), format="json").status_code,
                    expected(3, 201),
                )
                if delete_url_for is not None:
                    self.assertEqual(self.client.delete(delete_url_for()).status_code, expected(4, 204))

    def test_permission_set_levels(self):
        def create(level):
            return {"name": f"Created at {level}"}

        def delete_url():
            return f"{ROOT}/permission_set/{PermissionSet.objects.create(name='Doomed', change_user_id=1, creation_user_id=1).pk}/"

        self.check_levels(CREATE_PERMISSION_SET, "permission_set", create, {"project": 1}, delete_url)

    def test_group_levels(self):
        from NearBeach.models.permission.group import Group

        def delete_url():
            return f"{ROOT}/group/{Group.objects.create(name='Doomed', change_user_id=1, creation_user_id=1).pk}/"

        self.check_levels(CREATE_GROUP, "group", lambda level: {"name": f"Created at {level}"}, {"name": "Renamed"}, delete_url)

    def test_user_levels(self):
        self.check_levels(
            CREATE_USER,
            "user",
            lambda level: {
                "username": f"created{level}", "email": "c@example.com", "password1": PASSWORD, "password2": PASSWORD,
            },
            {"first_name": "Renamed"},
            None,
        )

    def test_user_password_reset_needs_level_two(self):
        admin = User.objects.get(username="admin")
        for level, expected in ((1, 403), (2, 204), (4, 204)):
            with self.subTest(level=level):
                self.client.force_login(make_delegate(admin, **{CREATE_USER: level}))

                response = self.client.post(f"{ROOT}/user/3/password/", {"password": PASSWORD}, format="json")

                self.assertEqual(response.status_code, expected)

    def test_assigning_people_needs_the_assign_field_and_lets_you_read_the_lists_you_pick_from(self):
        admin = User.objects.get(username="admin")
        self.client.force_login(make_delegate(admin, **{ASSIGN: 1}))

        for resource in ("group", "permission_set", "user", "user_group"):
            self.assertEqual(self.client.get(f"{ROOT}/{resource}/").status_code, 200, resource)
        body = {"user_list": [8], "group_list": [3], "permission_set_list": [5]}
        self.assertEqual(self.client.post(f"{ROOT}/user_group/", body, format="json").status_code, 403)

    def test_assigning_levels(self):
        admin = User.objects.get(username="admin")
        for level, create, update, delete in ((1, 403, 403, 403), (2, 403, 200, 403), (3, 201, 200, 403), (4, 201, 200, 204)):
            with self.subTest(level=level):
                self.client.force_login(make_delegate(admin, **{ASSIGN: level}))
                row = UserGroup.objects.create(
                    username_id=8, group_id=3, permission_set_id=5, change_user=admin, creation_user=admin
                )

                body = {"user_list": [9], "group_list": [3], "permission_set_list": [5]}
                self.assertEqual(self.client.post(f"{ROOT}/user_group/", body, format="json").status_code, create)
                self.assertEqual(
                    self.client.patch(f"{ROOT}/user_group/{row.pk}/", {"group_leader": True}, format="json").status_code, update
                )
                self.assertEqual(self.client.delete(f"{ROOT}/user_group/{row.pk}/").status_code, delete)

    def test_holding_the_group_field_lets_you_see_who_is_in_a_group(self):
        admin = User.objects.get(username="admin")
        self.client.force_login(make_delegate(admin, **{CREATE_GROUP: 1}))

        response = self.client.get(f"{ROOT}/user_group/?group=2")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["results"])

    def test_a_delegate_can_not_make_themselves_an_administrator(self):
        admin = User.objects.get(username="admin")
        delegate = make_delegate(admin, **{ASSIGN: 4, CREATE_USER: 4, CREATE_PERMISSION_SET: 4})
        self.client.force_login(delegate)

        into_administration = {"user_list": [delegate.pk], "group_list": [1], "permission_set_list": [5]}
        with_administration_set = {"user_list": [delegate.pk], "group_list": [3], "permission_set_list": [1]}
        promote = {"is_superuser": True}
        own_set = PermissionSet.objects.get(name="Delegate 0")

        self.assertEqual(self.client.post(f"{ROOT}/user_group/", into_administration, format="json").status_code, 400)
        self.assertEqual(self.client.post(f"{ROOT}/user_group/", with_administration_set, format="json").status_code, 400)
        self.assertEqual(self.client.patch(f"{ROOT}/user/{delegate.pk}/", promote, format="json").status_code, 403)
        self.assertEqual(
            self.client.patch(f"{ROOT}/permission_set/{own_set.pk}/", {CREATE_GROUP: 4}, format="json").status_code, 400
        )
        self.assertFalse(User.objects.get(pk=delegate.pk).is_superuser)


class AdministrationBehaviourTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_lists_are_paginated_and_searchable(self):
        for resource, term, expected in (
            ("permission_set", "extra", "Read Only + Extra"),
            ("group", "qa", "QA Team"),
            ("user", "team_leader", "team_leader"),
        ):
            with self.subTest(resource):
                everything = self.client.get(f"{ROOT}/{resource}/")
                found = self.client.get(f"{ROOT}/{resource}/?search={term}")

                self.assertEqual(everything.status_code, 200)
                self.assertIn("results", everything.data)
                self.assertEqual(len(found.data["results"]), 1)
                self.assertIn(expected, found.data["results"][0].values())

    def test_a_new_user_can_log_in_once_they_have_a_group(self):
        created = self.client.post(
            f"{ROOT}/user/",
            {"username": "fresh", "email": "fresh@example.com", "password1": PASSWORD, "password2": PASSWORD},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.client.post(
            f"{ROOT}/user_group/",
            {"user_list": [created.data["id"]], "group_list": [2], "permission_set_list": [5]},
            format="json",
        )

        self.client.logout()
        response = self.client.post(
            "/api/v1/authentication/", {"username": "fresh", "password": PASSWORD, "otp_token": ""}, format="json"
        )

        self.assertEqual(response.status_code, 200)

    def test_a_deactivated_user_can_no_longer_log_in(self):
        self.client.patch(f"{ROOT}/user/2/", {"is_active": False}, format="json")
        self.client.logout()

        response = self.client.post(
            "/api/v1/authentication/", {"username": "team_leader", "password": "Test1234$", "otp_token": ""}, format="json"
        )

        self.assertEqual(response.status_code, 401)

    def test_a_reset_password_works_for_the_next_login_and_old_one_does_not(self):
        self.client.post(f"{ROOT}/user/2/password/", {"password": PASSWORD}, format="json")
        self.client.logout()

        old = self.client.post(
            "/api/v1/authentication/", {"username": "team_leader", "password": "Test1234$", "otp_token": ""}, format="json"
        )
        new = self.client.post(
            "/api/v1/authentication/", {"username": "team_leader", "password": PASSWORD, "otp_token": ""}, format="json"
        )

        self.assertEqual((old.status_code, new.status_code), (401, 200))

    def test_resetting_your_own_password_keeps_you_signed_in(self):
        response = self.client.post(f"{ROOT}/user/1/password/", {"password": PASSWORD}, format="json")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get(f"{ROOT}/user/").status_code, 200)

    def test_the_responses_never_contain_a_password(self):
        for url in (f"{ROOT}/user/", f"{ROOT}/user/2/"):
            body = str(self.client.get(url).data).lower()

            self.assertNotIn("pbkdf2", body)
            self.assertNotIn("password", body)

    def test_changing_permissions_takes_effect_straight_away(self):
        """The permission cache is cleared when a user is removed from a group"""
        self.client.logout()
        self.client.force_login(User.objects.get(username="team_leader"))
        self.assertEqual(self.client.get("/api/v1/project/").status_code, 200)

        self.client.logout()
        self.client.force_login(User.objects.get(username="admin"))
        self.client.delete(f"{ROOT}/user_group/3/")

        self.client.logout()
        self.client.force_login(User.objects.get(username="team_leader"))
        self.assertEqual(self.client.get("/api/v1/project/").status_code, 403)

    def test_json_and_form_bodies_both_work_when_adding_people(self):
        body = {"user_list": [8], "group_list": [3], "permission_set_list": [5]}

        as_json = self.client.post(f"{ROOT}/user_group/", body, format="json")
        as_form = self.client.post(f"{ROOT}/user_group/", {"user_list": [9], "group_list": [3], "permission_set_list": [5]})

        self.assertEqual((as_json.status_code, as_form.status_code), (201, 201))

    def test_list_query_counts_do_not_grow_with_rows(self):
        def count(url):
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get(url).status_code, 200)
            return len(queries)

        admin = User.objects.get(username="admin")
        for url in (
            f"{ROOT}/permission_set/", f"{ROOT}/group/", f"{ROOT}/user/", f"{ROOT}/user_group/",
        ):
            with self.subTest(url):
                count(url)  # warms the caches
                small = count(url)
                for index in range(5):
                    ps = PermissionSet.objects.create(name=f"Extra {url}{index}", change_user=admin, creation_user=admin)
                    from NearBeach.models.permission.group import Group

                    group = Group.objects.create(name=f"Extra {url}{index}", change_user=admin, creation_user=admin)
                    user = User.objects.create_user(f"extra{abs(hash(url))}{index}", "e@example.com", PASSWORD)
                    UserGroup.objects.create(username=user, group=group, permission_set=ps, change_user=admin, creation_user=admin)

                self.assertEqual(small, count(url))
