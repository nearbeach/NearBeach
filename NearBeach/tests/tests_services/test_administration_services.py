"""Administration services called directly (permission sets, groups, users, user groups).

Fixture: users 1-9 (admin 1 and dark_admin 7 are superusers), groups 1 Administration / 2 QA Team / 3 Empty Group /
4 No Group, permission sets 1 Administration (every administration level 4) and 2-7 (none), usergroup rows 1-9.
`delegate` is made here: a non-superuser in QA Team whose permission set holds create_permission_set 3,
create_group 3, create_user 2 and assign_user_to_group 3.
"""
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.permission.group import Group
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.permission.permission_set import PermissionSet
from NearBeach.models.user import UserGroup
from NearBeach.services.administration.GroupAdminService import GroupAdminService
from NearBeach.services.administration.PermissionSetService import PermissionSetService
from NearBeach.services.administration.UserAdminService import UserAdminService
from NearBeach.services.administration.UserGroupService import UserGroupService


class AdministrationServiceBase:
    fixtures = ["NearBeach_basic_setup.json"]
    password = "Str0ng-and-Unusual-pw-9!"

    def setUp(self):
        self.admin = User.objects.get(username="admin")
        self.delegate = User.objects.create_user("delegate", "delegate@example.com", self.password)
        delegate_set = PermissionSet.objects.create(
            name="Delegate",
            administration_create_permission_set=3,
            administration_create_group=3,
            administration_create_user=2,
            administration_assign_user_to_group=3,
            change_user=self.admin,
            creation_user=self.admin,
        )
        UserGroup.objects.create(
            username=self.delegate, group_id=2, permission_set=delegate_set,
            change_user=self.admin, creation_user=self.admin,
        )

    def request(self, data=None, query=None, user=None):
        return SimpleNamespace(
            data=data or {}, user=user or self.admin, method="POST", query_params=query or {}, META={},
        )

    @staticmethod
    def audit(object_type, object_id):
        return AuditLog.objects.filter(object_type=object_type, object_id=object_id)


class PermissionSetServiceTests(AdministrationServiceBase, TestCase):
    @staticmethod
    def service(pk=0):
        return PermissionSetService(destination="permission_set", location_id=pk)

    def test_create_defaults_every_level_to_none(self):
        data, http_status = self.service().create(self.request({"name": "Auditors", "project": 1, "document": 1}))

        self.assertEqual(http_status, status.HTTP_201_CREATED)
        self.assertEqual((data["name"], data["project"], data["document"], data["task"]), ("Auditors", 1, 1, 0))
        self.assertTrue(PermissionSet.objects.filter(pk=data["id"], is_deleted=False).exists())

    def test_create_rejects_bad_input_and_saves_nothing(self):
        before = PermissionSet.objects.count()

        for name, body in {
            "empty": {},
            "blank name": {"name": "   "},
            "duplicate name": {"name": "read only"},
            "level too high": {"name": "X", "project": 5},
            "boolean too high": {"name": "X", "document": 2},
            "not a number": {"name": "X", "task": "lots"},
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request(body))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(PermissionSet.objects.count(), before)

    def test_update_changes_only_what_is_sent_and_adds_no_row(self):
        before = PermissionSet.objects.count()

        data, http_status = self.service(5).update(self.request({"project": 2}))

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual((data["project"], data["name"]), (2, "Read Only"))
        self.assertEqual(PermissionSet.objects.count(), before)

    def test_renaming_a_set_to_its_own_name_is_allowed(self):
        _, http_status = self.service(5).update(self.request({"name": "READ ONLY"}))

        self.assertEqual(http_status, status.HTTP_200_OK)

    def test_the_administration_set_is_protected(self):
        self.assertEqual(self.service(1).update(self.request({"name": "x"}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.service(1).delete(self.request())[1], status.HTTP_400_BAD_REQUEST)
        self.assertFalse(PermissionSet.objects.get(pk=1).is_deleted)

    def test_delete_is_soft_and_removes_the_people_holding_it(self):
        _, http_status = self.service(5).delete(self.request())

        self.assertEqual(http_status, status.HTTP_204_NO_CONTENT)
        self.assertTrue(PermissionSet.objects.get(pk=5).is_deleted)
        self.assertFalse(UserGroup.objects.filter(permission_set_id=5, is_deleted=False).exists())
        self.assertEqual(self.service(5).retrieve()[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(5).delete(self.request())[1], status.HTTP_404_NOT_FOUND)

    def test_unknown_id_is_404(self):
        self.assertEqual(self.service(999).retrieve()[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(999).update(self.request({"name": "x"}))[1], status.HTTP_404_NOT_FOUND)

    def test_list_searches_the_name_orders_it_and_skips_deleted(self):
        PermissionSet.objects.filter(pk=6).update(is_deleted=True)

        found = self.service().get_object_list(self.request(query={"search": "read only"}))
        everything = self.service().get_object_list(self.request())

        self.assertEqual([item.name for item in found], ["Read Only"])
        names = [item.name for item in everything]
        self.assertEqual(names, sorted(names))
        self.assertNotIn("Read Only + Extra", names)

    def test_writes_are_audited(self):
        data, _ = self.service().create(self.request({"name": "Audited"}))
        self.assertEqual([a.action for a in self.audit("permission_set", data["id"])], ["create"])

        self.service(data["id"]).update(self.request({"project": 3}))
        update = self.audit("permission_set", data["id"]).get(action="update")
        self.assertEqual(list(update.changes), ["project"])

        # A change that changes nothing writes nothing
        self.service(data["id"]).update(self.request({"project": 3}))
        self.assertEqual(self.audit("permission_set", data["id"]).filter(action="update").count(), 1)

        self.service(data["id"]).delete(self.request())
        self.assertTrue(self.audit("permission_set", data["id"]).filter(action="delete").exists())

    def test_a_delegate_can_not_grant_more_administration_than_they_hold(self):
        for name, body in {
            "above their create_user": {"administration_create_user": 3},
            "a level they hold none of": {"administration_assign_user_to_group": 4},
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request({"name": name, **body}, user=self.delegate))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        _, http_status = self.service().create(
            self.request({"name": "Equal", "administration_create_user": 2, "project": 4}, user=self.delegate)
        )
        self.assertEqual(http_status, status.HTTP_201_CREATED)

    def test_a_delegate_can_leave_a_high_level_unchanged_but_not_raise_it(self):
        PermissionSet.objects.filter(pk=5).update(administration_create_group=4)

        _, same = self.service(5).update(self.request({"administration_create_group": 4, "project": 2}, user=self.delegate))
        _, higher = self.service(5).update(self.request({"administration_create_user": 3}, user=self.delegate))

        self.assertEqual(same, status.HTTP_200_OK)
        self.assertEqual(higher, status.HTTP_400_BAD_REQUEST)

    def test_a_superuser_can_grant_any_level(self):
        _, http_status = self.service().create(self.request({"name": "Big", "administration_create_user": 4}))

        self.assertEqual(http_status, status.HTTP_201_CREATED)


class GroupAdminServiceTests(AdministrationServiceBase, TestCase):
    @staticmethod
    def service(pk=0):
        return GroupAdminService(destination="group", location_id=pk)

    def test_create_with_and_without_a_parent(self):
        top, top_status = self.service().create(self.request({"name": "Top"}))
        child, child_status = self.service().create(self.request({"name": "Child", "parent_group": top["id"]}))

        self.assertEqual((top_status, child_status), (status.HTTP_201_CREATED, status.HTTP_201_CREATED))
        self.assertIsNone(top["parent_group"])
        self.assertEqual((child["parent_group"], child["parent_group_name"]), (top["id"], "Top"))

    def test_create_rejects_bad_input_and_saves_nothing(self):
        before = Group.objects.count()
        Group.objects.filter(pk=3).update(is_deleted=True)

        for name, body in {
            "empty": {},
            "blank": {"name": " "},
            "too long": {"name": "x" * 51},
            "duplicate": {"name": "qa team"},
            "unknown parent": {"name": "X", "parent_group": 999},
            "deleted parent": {"name": "X", "parent_group": 3},
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request(body))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(Group.objects.count(), before)

    def test_a_deleted_groups_name_can_be_used_again(self):
        Group.objects.filter(pk=3).update(is_deleted=True)

        _, http_status = self.service().create(self.request({"name": "Empty Group"}))

        self.assertEqual(http_status, status.HTTP_201_CREATED)

    def test_a_group_can_not_become_its_own_ancestor(self):
        a, _ = self.service().create(self.request({"name": "A"}))
        b, _ = self.service().create(self.request({"name": "B", "parent_group": a["id"]}))
        c, _ = self.service().create(self.request({"name": "C", "parent_group": b["id"]}))

        for name, parent in (("itself", a["id"]), ("its child", b["id"]), ("its grandchild", c["id"])):
            with self.subTest(name):
                _, http_status = self.service(a["id"]).update(self.request({"parent_group": parent}))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

    def test_update_renames_and_reparents_and_can_clear_the_parent(self):
        data, http_status = self.service(2).update(self.request({"name": "QA", "parent_group": 3}))
        self.assertEqual((http_status, data["name"], data["parent_group"]), (status.HTTP_200_OK, "QA", 3))

        data, _ = self.service(2).update(self.request({"parent_group": None}))
        self.assertIsNone(data["parent_group"])

    def test_the_administration_group_is_protected(self):
        self.assertEqual(self.service(1).update(self.request({"name": "x"}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.service(1).delete(self.request())[1], status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Group.objects.get(pk=1).is_deleted)

    def test_delete_is_soft_and_clears_everything_attached(self):
        ObjectAssignment.objects.create(group_id=2, project_id=1, change_user=self.admin, creation_user=self.admin)
        child, _ = self.service().create(self.request({"name": "Child", "parent_group": 2}))
        self.service(2).update(self.request({"parent_group": 3}))

        _, http_status = self.service(2).delete(self.request())

        self.assertEqual(http_status, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Group.objects.get(pk=2).is_deleted)
        self.assertFalse(UserGroup.objects.filter(group_id=2, is_deleted=False).exists())
        self.assertFalse(ObjectAssignment.objects.filter(group_id=2, is_deleted=False).exists())
        # The child moves up to the deleted group's parent
        self.assertEqual(Group.objects.get(pk=child["id"]).parent_group_id, 3)
        self.assertEqual(self.service(2).delete(self.request())[1], status.HTTP_404_NOT_FOUND)

    def test_list_searches_orders_and_skips_deleted(self):
        Group.objects.filter(pk=4).update(is_deleted=True)

        found = self.service().get_object_list(self.request(query={"search": "qa"}))
        everything = [group.name for group in self.service().get_object_list(self.request())]

        self.assertEqual([group.name for group in found], ["QA Team"])
        self.assertEqual(everything, sorted(everything))
        self.assertNotIn("No Group", everything)

    def test_writes_are_audited(self):
        data, _ = self.service().create(self.request({"name": "Audited"}))
        self.service(data["id"]).update(self.request({"name": "Renamed"}))
        self.service(data["id"]).update(self.request({"name": "Renamed"}))
        self.service(data["id"]).delete(self.request())

        actions = [a.action for a in self.audit("group", data["id"]).order_by("id")]
        self.assertEqual(actions, ["create", "update", "delete"])

    def test_the_initial_data_group_list_sees_a_new_group_straight_away(self):
        from NearBeach.views.api_v1.user.user_initial_data_api_view import UserInitialDataView

        UserInitialDataView._get_all_groups()
        self.service().create(self.request({"name": "Fresh"}))

        self.assertIn("Fresh", [group.name for group in UserInitialDataView._get_all_groups()])


class UserAdminServiceTests(AdministrationServiceBase, TestCase):
    @staticmethod
    def service(pk=0):
        return UserAdminService(destination="user", location_id=pk)

    def body(self, **overrides):
        return {
            "username": "newperson", "email": "new@example.com", "first_name": "New", "last_name": "Person",
            "password1": self.password, "password2": self.password, **overrides,
        }

    def test_create_hashes_the_password_and_never_returns_it(self):
        data, http_status = self.service().create(self.request(self.body()))

        self.assertEqual(http_status, status.HTTP_201_CREATED)
        self.assertNotIn("password1", data)
        self.assertNotIn("password", data)
        user = User.objects.get(pk=data["id"])
        self.assertTrue(user.check_password(self.password))
        self.assertEqual((user.is_active, user.is_superuser), (True, False))

    def test_create_rejects_bad_input_and_saves_nothing(self):
        before = User.objects.count()

        for name, body in {
            "no username": self.body(username=""),
            "duplicate username": self.body(username="team_leader"),
            "duplicate username in other case": self.body(username="TEAM_LEADER"),
            "bad username": self.body(username="has space"),
            "no email": self.body(email=""),
            "bad email": self.body(email="nope"),
            "no password": {k: v for k, v in self.body().items() if not k.startswith("password")},
            "mismatch": self.body(password2="Different-pw-1!"),
            "too short": self.body(password1="a1!", password2="a1!"),
            "too common": self.body(password1="password", password2="password"),
            "all numbers": self.body(password1="48203948203", password2="48203948203"),
            "same as username": self.body(username="newperson", password1="newperson", password2="newperson"),
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request(body))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(User.objects.count(), before)

    def test_only_a_superuser_can_create_a_superuser(self):
        _, refused = self.service().create(self.request(self.body(is_superuser=True), user=self.delegate))
        data, allowed = self.service().create(self.request(self.body(is_superuser=True)))

        self.assertEqual(refused, status.HTTP_403_FORBIDDEN)
        self.assertEqual(allowed, status.HTTP_201_CREATED)
        self.assertTrue(data["is_superuser"])
        self.assertFalse(User.objects.filter(username="newperson", is_superuser=False).exists())

    def test_update_changes_the_details_but_never_the_username(self):
        data, http_status = self.service(2).update(
            self.request({"first_name": "Lee", "email": "lee@example.com", "username": "hacked"})
        )

        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertEqual((data["first_name"], data["email"], data["username"]), ("Lee", "lee@example.com", "team_leader"))

    def test_update_can_deactivate_someone_else(self):
        data, _ = self.service(3).update(self.request({"is_active": False}))

        self.assertFalse(data["is_active"])
        self.assertFalse(User.objects.get(pk=3).is_active)

    def test_update_ignores_a_password_in_the_body(self):
        old = User.objects.get(pk=3).password

        self.service(3).update(self.request({"password1": "x", "password2": "x", "first_name": "A"}))

        self.assertEqual(User.objects.get(pk=3).password, old)

    def test_nobody_locks_themselves_out(self):
        self.assertEqual(self.service(1).update(self.request({"is_active": False}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.service(1).update(self.request({"is_superuser": False}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.get(pk=1).is_active and User.objects.get(pk=1).is_superuser)

    def test_only_a_superuser_can_change_a_superuser(self):
        for body in ({"first_name": "x"}, {"is_active": False}, {"is_superuser": False}):
            with self.subTest(body):
                _, http_status = self.service(7).update(self.request(body, user=self.delegate))

                self.assertEqual(http_status, status.HTTP_403_FORBIDDEN)

        self.assertEqual(self.service(7).update(self.request({"first_name": "Dark"}))[1], status.HTTP_200_OK)

    def test_only_a_superuser_can_promote_a_user(self):
        _, refused = self.service(3).update(self.request({"is_superuser": True}, user=self.delegate))
        # Sending the value it already has is not a change
        _, same = self.service(3).update(self.request({"is_superuser": False, "first_name": "Same"}, user=self.delegate))
        data, allowed = self.service(3).update(self.request({"is_superuser": True}))

        self.assertEqual((refused, same, allowed), (status.HTTP_403_FORBIDDEN, status.HTTP_200_OK, status.HTTP_200_OK))
        self.assertTrue(data["is_superuser"])

    def test_unknown_user_is_404(self):
        self.assertEqual(self.service(999).retrieve()[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(999).update(self.request({"first_name": "x"}))[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(999).reset_password(self.request({"password": self.password}))[1], status.HTTP_404_NOT_FOUND)

    def test_users_can_not_be_deleted(self):
        self.assertEqual(self.service(3).delete(self.request())[1], status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(User.objects.filter(pk=3).exists())

    def test_list_searches_every_field_and_filters_by_active(self):
        User.objects.filter(pk=5).update(is_active=False)

        by_name = self.service().get_object_list(self.request(query={"search": "team leader"}))
        by_email = self.service().get_object_list(self.request(query={"search": "delegate@example.com"}))
        by_id = self.service().get_object_list(self.request(query={"search": "3"}))
        inactive = self.service().get_object_list(self.request(query={"is_active": "false"}))

        self.assertEqual([u.username for u in by_email], ["delegate"])
        self.assertIn(3, [u.pk for u in by_id])
        self.assertEqual([u.pk for u in inactive], [5])
        self.assertTrue(all(u.pk != 2 or u.username == "team_leader" for u in by_name))

    def test_reset_password_changes_it_and_logs_that_it_changed_without_the_password(self):
        new_password = "Another-Str0ng-pw-7!"

        _, http_status = self.service(3).reset_password(self.request({"password": new_password}))

        self.assertEqual(http_status, status.HTTP_204_NO_CONTENT)
        self.assertTrue(User.objects.get(pk=3).check_password(new_password))
        entry = self.audit("user", 3).get(summary="Password reset")
        self.assertEqual(entry.changes, {"password": {"old": "***", "new": "***"}})
        self.assertNotIn(new_password, str(entry.changes))

    def test_reset_password_rejects_weak_passwords_and_changes_nothing(self):
        old = User.objects.get(pk=3).password

        for password in ("short1!", "password", "12345678901", ""):
            with self.subTest(password):
                _, http_status = self.service(3).reset_password(self.request({"password": password}))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(User.objects.get(pk=3).password, old)

    def test_only_a_superuser_can_reset_a_superusers_password(self):
        _, http_status = self.service(7).reset_password(self.request({"password": self.password}, user=self.delegate))

        self.assertEqual(http_status, status.HTTP_403_FORBIDDEN)

    def test_writes_are_audited_and_the_password_hash_is_masked(self):
        data, _ = self.service().create(self.request(self.body()))
        created = self.audit("user", data["id"]).get(action="create")
        self.assertEqual(created.changes["password"]["new"], "***")

        self.service(data["id"]).update(self.request({"first_name": "Changed"}))
        self.service(data["id"]).update(self.request({"first_name": "Changed"}))

        updates = self.audit("user", data["id"]).filter(action="update")
        self.assertEqual(updates.count(), 1)
        self.assertEqual(list(updates.get().changes), ["first_name"])


class UserGroupServiceTests(AdministrationServiceBase, TestCase):
    @staticmethod
    def service(pk=0):
        return UserGroupService(destination="user_group", location_id=pk)

    def test_create_adds_every_combination_once(self):
        data, http_status = self.service().create(
            self.request({"user_list": [8, 9], "group_list": [3, 4], "permission_set_list": [5, 6]})
        )

        self.assertEqual(http_status, status.HTTP_201_CREATED)
        self.assertEqual(len(data), 8)
        self.assertEqual(
            UserGroup.objects.filter(username_id__in=[8, 9], group_id__in=[3, 4], is_deleted=False).count(), 8
        )

        # Doing it again adds nothing
        again, _ = self.service().create(
            self.request({"user_list": [8, 9], "group_list": [3, 4], "permission_set_list": [5, 6]})
        )
        self.assertEqual(again, [])
        self.assertEqual(UserGroup.objects.filter(username_id__in=[8, 9], group_id__in=[3, 4]).count(), 8)

    def test_create_can_make_the_new_rows_group_leaders(self):
        data, _ = self.service().create(
            self.request({"user_list": [8], "group_list": [3], "permission_set_list": [5], "group_leader": True})
        )

        self.assertTrue(data[0]["group_leader"])

    def test_create_rejects_bad_input_and_saves_nothing(self):
        before = UserGroup.objects.count()
        Group.objects.filter(pk=4).update(is_deleted=True)

        for name, body in {
            "empty": {},
            "no users": {"user_list": [], "group_list": [3], "permission_set_list": [5]},
            "no groups": {"user_list": [8], "group_list": [], "permission_set_list": [5]},
            "no permission sets": {"user_list": [8], "group_list": [3], "permission_set_list": []},
            "unknown user": {"user_list": [999], "group_list": [3], "permission_set_list": [5]},
            "deleted group": {"user_list": [8], "group_list": [4], "permission_set_list": [5]},
            "unknown permission set": {"user_list": [8], "group_list": [3], "permission_set_list": [999]},
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request(body))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(UserGroup.objects.count(), before)

    def test_a_delegate_can_not_touch_the_administration_group_or_set(self):
        for name, body in {
            "administration group": {"user_list": [8], "group_list": [1], "permission_set_list": [5]},
            "administration set": {"user_list": [8], "group_list": [3], "permission_set_list": [1]},
        }.items():
            with self.subTest(name):
                _, http_status = self.service().create(self.request({**body}, user=self.delegate))

                self.assertEqual(http_status, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(
            self.service().create(self.request(
                {"user_list": [8], "group_list": [1], "permission_set_list": [1]}))[1],
            status.HTTP_201_CREATED,
        )

    def test_a_delegate_can_not_grant_a_set_with_more_administration_than_their_own(self):
        PermissionSet.objects.filter(pk=5).update(administration_create_user=3)

        _, too_much = self.service().create(
            self.request({"user_list": [8], "group_list": [3], "permission_set_list": [5]}, user=self.delegate)
        )
        _, fine = self.service().create(
            self.request({"user_list": [8], "group_list": [3], "permission_set_list": [4]}, user=self.delegate)
        )

        self.assertEqual((too_much, fine), (status.HTTP_400_BAD_REQUEST, status.HTTP_201_CREATED))

    def test_a_delegate_can_not_change_a_superusers_groups(self):
        _, http_status = self.service().create(
            self.request({"user_list": [7], "group_list": [3], "permission_set_list": [5]}, user=self.delegate)
        )
        _, removed = self.service(7).delete(self.request(user=self.delegate))
        _, updated = self.service(7).update(self.request({"group_leader": True}, user=self.delegate))

        self.assertEqual((http_status, removed, updated), (status.HTTP_403_FORBIDDEN,) * 3)

    def test_update_sets_the_group_leader_flag(self):
        data, http_status = self.service(6).update(self.request({"group_leader": True}))

        self.assertEqual((http_status, data["group_leader"]), (status.HTTP_200_OK, True))
        self.assertTrue(UserGroup.objects.get(pk=6).group_leader)

    def test_update_rejects_anything_but_the_flag(self):
        self.assertEqual(self.service(6).update(self.request({}))[1], status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.service(6).update(self.request({"group_leader": "maybe"}))[1], status.HTTP_400_BAD_REQUEST)

    def test_delete_is_soft(self):
        _, http_status = self.service(6).delete(self.request())

        self.assertEqual(http_status, status.HTTP_204_NO_CONTENT)
        self.assertTrue(UserGroup.objects.get(pk=6).is_deleted)
        self.assertEqual(self.service(6).delete(self.request())[1], status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.service(6).update(self.request({"group_leader": True}))[1], status.HTTP_404_NOT_FOUND)

    def test_list_filters_and_skips_deleted_rows(self):
        UserGroup.objects.filter(pk=6).update(is_deleted=True)

        by_group = self.service().get_object_list(self.request(query={"group": "2"}))
        by_user = self.service().get_object_list(self.request(query={"user": "1"}))
        by_set = self.service().get_object_list(self.request(query={"permission_set": "1"}))
        nonsense = self.service().get_object_list(self.request(query={"group": "abc"}))

        self.assertNotIn(6, [row.pk for row in by_group])
        self.assertEqual({row.username_id for row in by_user}, {1})
        self.assertEqual({row.permission_set_id for row in by_set}, {1})
        self.assertEqual(list(nonsense), [])

    def test_rows_of_deleted_groups_and_sets_are_not_listed(self):
        Group.objects.filter(pk=2).update(is_deleted=True)

        self.assertFalse([row for row in self.service().get_object_list(self.request()) if row.group_id == 2])

    def test_writes_are_audited(self):
        data, _ = self.service().create(self.request({"user_list": [8], "group_list": [3], "permission_set_list": [5]}))
        row_id = data[0]["id"]
        self.service(row_id).update(self.request({"group_leader": True}))
        self.service(row_id).update(self.request({"group_leader": True}))
        self.service(row_id).delete(self.request())

        actions = [a.action for a in self.audit("user_group", row_id).order_by("id")]
        self.assertEqual(actions, ["create", "update", "delete"])
