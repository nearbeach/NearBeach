"""Serializers for administering who is in which group with which permission set"""
from django.contrib.auth.models import User
from rest_framework import serializers

from NearBeach.models.permission.group import Group
from NearBeach.models.permission.permission_set import PermissionSet
from NearBeach.models.user import UserGroup


class UserGroupSerializer(serializers.ModelSerializer):
    """One row: a user, in a group, holding a permission set"""
    id = serializers.IntegerField(read_only=True)
    user = serializers.IntegerField(source="username_id", read_only=True)
    username = serializers.CharField(source="username.username", read_only=True)
    first_name = serializers.CharField(source="username.first_name", read_only=True)
    last_name = serializers.CharField(source="username.last_name", read_only=True)
    email = serializers.CharField(source="username.email", read_only=True)
    group = serializers.IntegerField(source="group_id", read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True)
    permission_set = serializers.IntegerField(source="permission_set_id", read_only=True)
    permission_set_name = serializers.CharField(source="permission_set.name", read_only=True)

    class Meta:
        model = UserGroup
        fields = [
            "id",
            "user",
            "username",
            "first_name",
            "last_name",
            "email",
            "group",
            "group_name",
            "permission_set",
            "permission_set_name",
            "group_leader",
        ]


class UserGroupCreateSerializer(serializers.Serializer):
    """Add every user in `user_list` to every group in `group_list`, with every permission set in `permission_set_list`"""
    user_list = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), many=True, allow_empty=False)
    group_list = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.filter(is_deleted=False), many=True, allow_empty=False
    )
    permission_set_list = serializers.PrimaryKeyRelatedField(
        queryset=PermissionSet.objects.filter(is_deleted=False), many=True, allow_empty=False
    )
    group_leader = serializers.BooleanField(required=False, default=False)


class UserGroupUpdateSerializer(serializers.Serializer):
    """Only the group leader flag changes - to move someone, remove the row and add another"""
    group_leader = serializers.BooleanField(required=True)
