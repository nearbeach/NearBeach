"""Administration endpoints - permission sets, groups, users and who holds what.

None of these objects belong to a group, so access comes from the `administration_*` levels of the user's permission
sets (superusers always pass) through `@admin_permission`, rather than the object and destination decorators.
Levels: 1 view, 2 edit, 3 create, 4 delete.
"""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.administration_docs import (
    GROUP_ADMIN_SCHEMA,
    PERMISSION_SET_ADMIN_SCHEMA,
    USER_ADMIN_SCHEMA,
    USER_GROUP_ADMIN_SCHEMA,
)
from NearBeach.decorators.check_user_permissions.admin_permission import admin_permission
from NearBeach.models.permission.group import Group
from NearBeach.models.permission.permission_set import PermissionSet
from NearBeach.models.user import UserGroup
from django.contrib.auth.models import User
from NearBeach.serializers.administration.group_serializer import GroupAdminSerializer
from NearBeach.serializers.administration.permission_set_serializer import PermissionSetSerializer
from NearBeach.serializers.administration.user_group_serializer import UserGroupSerializer
from NearBeach.serializers.administration.user_serializer import UserAdminSerializer
from NearBeach.services.administration.GroupAdminService import GroupAdminService
from NearBeach.services.administration.PermissionSetService import PermissionSetService
from NearBeach.services.administration.UserAdminService import UserAdminService
from NearBeach.services.administration.UserGroupService import UserGroupService

PERMISSION_SET_FIELD = "administration_create_permission_set"
GROUP_FIELD = "administration_create_group"
USER_FIELD = "administration_create_user"
ASSIGN_FIELD = "administration_assign_user_to_group"

# Whoever can assign people needs to see the lists they pick from
PERMISSION_SET_READ_FIELDS = [PERMISSION_SET_FIELD, ASSIGN_FIELD]
GROUP_READ_FIELDS = [GROUP_FIELD, ASSIGN_FIELD]
USER_READ_FIELDS = [USER_FIELD, ASSIGN_FIELD]
# The member lists on the group, permission set and user pages
USER_GROUP_READ_FIELDS = [ASSIGN_FIELD, GROUP_FIELD, PERMISSION_SET_FIELD, USER_FIELD]


def _paginated(viewset, results, serializer_class):
    page = viewset.paginate_queryset(results)
    if page is not None:
        return viewset.get_paginated_response(serializer_class(page, many=True).data)

    return Response(data={"Issue with pagination of object"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@apply_schema(PERMISSION_SET_ADMIN_SCHEMA)
class PermissionSetAdminViewSet(viewsets.ModelViewSet):
    """Administer permission sets"""
    queryset = PermissionSet.objects.filter(is_deleted=False)
    serializer_class = PermissionSetSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    @staticmethod
    @admin_permission(PERMISSION_SET_FIELD, 3)
    def create(request, *args, **kwargs):
        data, http_status = PermissionSetService(destination="permission_set", location_id=0).create(request)

        return Response(data=data, status=http_status)

    @staticmethod
    @admin_permission(PERMISSION_SET_FIELD, 4)
    def destroy(request, pk, *args, **kwargs):
        data, http_status = PermissionSetService(destination="permission_set", location_id=pk).delete(request)

        return Response(data=data, status=http_status)

    @admin_permission(PERMISSION_SET_READ_FIELDS, 1)
    def list(self, request, *args, **kwargs):
        results = PermissionSetService(destination="permission_set", location_id=0).get_object_list(request)

        return _paginated(self, results, PermissionSetSerializer)

    @staticmethod
    @admin_permission(PERMISSION_SET_FIELD, 2)
    def partial_update(request, pk, *args, **kwargs):
        data, http_status = PermissionSetService(destination="permission_set", location_id=pk).update(request)

        return Response(data=data, status=http_status)

    @staticmethod
    @admin_permission(PERMISSION_SET_READ_FIELDS, 1)
    def retrieve(request, pk, *args, **kwargs):
        data, http_status = PermissionSetService(destination="permission_set", location_id=pk).retrieve()

        return Response(data=data, status=http_status)


@apply_schema(GROUP_ADMIN_SCHEMA)
class GroupAdminViewSet(viewsets.ModelViewSet):
    """Administer groups"""
    queryset = Group.objects.filter(is_deleted=False)
    serializer_class = GroupAdminSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    @staticmethod
    @admin_permission(GROUP_FIELD, 3)
    def create(request, *args, **kwargs):
        data, http_status = GroupAdminService(destination="group", location_id=0).create(request)

        return Response(data=data, status=http_status)

    @staticmethod
    @admin_permission(GROUP_FIELD, 4)
    def destroy(request, pk, *args, **kwargs):
        data, http_status = GroupAdminService(destination="group", location_id=pk).delete(request)

        return Response(data=data, status=http_status)

    @admin_permission(GROUP_READ_FIELDS, 1)
    def list(self, request, *args, **kwargs):
        results = GroupAdminService(destination="group", location_id=0).get_object_list(request)

        return _paginated(self, results, GroupAdminSerializer)

    @staticmethod
    @admin_permission(GROUP_FIELD, 2)
    def partial_update(request, pk, *args, **kwargs):
        data, http_status = GroupAdminService(destination="group", location_id=pk).update(request)

        return Response(data=data, status=http_status)

    @staticmethod
    @admin_permission(GROUP_READ_FIELDS, 1)
    def retrieve(request, pk, *args, **kwargs):
        data, http_status = GroupAdminService(destination="group", location_id=pk).retrieve()

        return Response(data=data, status=http_status)


@apply_schema(USER_ADMIN_SCHEMA)
class UserAdminViewSet(viewsets.ModelViewSet):
    """Administer users"""
    queryset = User.objects.all()
    serializer_class = UserAdminSerializer
    http_method_names = ["get", "post", "patch"]

    @staticmethod
    @admin_permission(USER_FIELD, 3)
    def create(request, *args, **kwargs):
        data, http_status = UserAdminService(destination="user", location_id=0).create(request)

        return Response(data=data, status=http_status)

    @admin_permission(USER_READ_FIELDS, 1)
    def list(self, request, *args, **kwargs):
        results = UserAdminService(destination="user", location_id=0).get_object_list(request)

        return _paginated(self, results, UserAdminSerializer)

    @staticmethod
    @admin_permission(USER_FIELD, 2)
    def partial_update(request, pk, *args, **kwargs):
        data, http_status = UserAdminService(destination="user", location_id=pk).update(request)

        return Response(data=data, status=http_status)

    @staticmethod
    @admin_permission(USER_READ_FIELDS, 1)
    def retrieve(request, pk, *args, **kwargs):
        data, http_status = UserAdminService(destination="user", location_id=pk).retrieve()

        return Response(data=data, status=http_status)

    @action(methods=["POST"], detail=True, url_path="password", pagination_class=None)
    @admin_permission(USER_FIELD, 2)
    def password(self, request, pk, *args, **kwargs):
        data, http_status = UserAdminService(destination="user", location_id=pk).reset_password(request)

        return Response(data=data, status=http_status)


@apply_schema(USER_GROUP_ADMIN_SCHEMA)
class UserGroupAdminViewSet(viewsets.ModelViewSet):
    """Administer who is in which group, holding which permission set"""
    queryset = UserGroup.objects.filter(is_deleted=False)
    serializer_class = UserGroupSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    @staticmethod
    @admin_permission(ASSIGN_FIELD, 3)
    def create(request, *args, **kwargs):
        data, http_status = UserGroupService(destination="user_group", location_id=0).create(request)

        return Response(data=data, status=http_status)

    @staticmethod
    @admin_permission(ASSIGN_FIELD, 4)
    def destroy(request, pk, *args, **kwargs):
        data, http_status = UserGroupService(destination="user_group", location_id=int(pk)).delete(request)

        return Response(data=data, status=http_status)

    @admin_permission(USER_GROUP_READ_FIELDS, 1)
    def list(self, request, *args, **kwargs):
        results = UserGroupService(destination="user_group", location_id=0).get_object_list(request)

        return _paginated(self, results, UserGroupSerializer)

    @staticmethod
    @admin_permission(ASSIGN_FIELD, 2)
    def partial_update(request, pk, *args, **kwargs):
        data, http_status = UserGroupService(destination="user_group", location_id=int(pk)).update(request)

        return Response(data=data, status=http_status)
