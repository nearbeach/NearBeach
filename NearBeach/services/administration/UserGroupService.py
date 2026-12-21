"""Service for administering who is in which group, holding which permission set"""
from typing import Any, List, Optional

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework import status

from NearBeach.models.user import UserGroup
from NearBeach.serializers.administration.user_group_serializer import (
    UserGroupCreateSerializer,
    UserGroupSerializer,
    UserGroupUpdateSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.administration import (
    ADMINISTRATION_FIELDS,
    ADMINISTRATION_GROUP_ID,
    ADMINISTRATION_PERMISSION_SET_ID,
    levels_above_user,
)

ADMINISTRATION_MESSAGE = "Only a superuser can change who is in the Administration group or holds the Administration permission set."
ONLY_SUPERUSERS = "Only a superuser can change a superuser's groups."


class UserGroupService(ObjectServiceAbstraction):
    """Add, list, update (group leader) and remove the rows tying a user to a group and a permission set"""

    @staticmethod
    def _list_queryset() -> QuerySet[UserGroup]:
        return UserGroup.objects.filter(
            is_deleted=False,
            group__is_deleted=False,
            permission_set__is_deleted=False,
        ).select_related("username", "group", "permission_set")

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = UserGroupCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        users = serializer.validated_data["user_list"]
        groups = serializer.validated_data["group_list"]
        permission_sets = serializer.validated_data["permission_set_list"]

        if not request.user.is_superuser:
            if any(user.is_superuser for user in users):
                return {"detail": ONLY_SUPERUSERS}, status.HTTP_403_FORBIDDEN
            if any(group.pk == ADMINISTRATION_GROUP_ID for group in groups) or any(
                permission_set.pk == ADMINISTRATION_PERMISSION_SET_ID for permission_set in permission_sets
            ):
                return {"detail": ADMINISTRATION_MESSAGE}, status.HTTP_400_BAD_REQUEST

            # Handing out a permission set hands out its administration levels, so no more than the user holds
            for permission_set in permission_sets:
                too_high = levels_above_user(
                    request.user,
                    {field: getattr(permission_set, field) for field in ADMINISTRATION_FIELDS},
                )
                if too_high:
                    return (
                        {"detail": f"'{permission_set.name}' grants more than your own level for: {', '.join(too_high)}."},
                        status.HTTP_400_BAD_REQUEST,
                    )

        created: List[UserGroup] = []
        with transaction.atomic():
            for user in users:
                for group in groups:
                    for permission_set in permission_sets:
                        # Already holding exactly this - a second row would only be a duplicate
                        if UserGroup.objects.filter(
                            is_deleted=False, username=user, group=group, permission_set=permission_set
                        ).exists():
                            continue

                        row = UserGroup.objects.create(
                            username=user,
                            group=group,
                            permission_set=permission_set,
                            group_leader=serializer.validated_data["group_leader"],
                            change_user=request.user,
                            creation_user=request.user,
                        )
                        AuditService.record_create(request, "user_group", row)
                        created.append(row)

        ids = [row.pk for row in created]
        return UserGroupSerializer(self._list_queryset().filter(pk__in=ids), many=True).data, status.HTTP_201_CREATED

    @staticmethod
    def _find(object_id: Optional[int]) -> Optional[UserGroup]:
        return UserGroup.objects.filter(pk=object_id, is_deleted=False).select_related("username").first()

    @staticmethod
    def _refused(request: AuthenticatedRequest, row: UserGroup) -> Optional[ServiceResponse]:
        """The rules shared by changing and removing a row - None when allowed"""
        if request.user.is_superuser:
            return None
        if row.username.is_superuser:
            return {"detail": ONLY_SUPERUSERS}, status.HTTP_403_FORBIDDEN
        if row.group_id == ADMINISTRATION_GROUP_ID or row.permission_set_id == ADMINISTRATION_PERMISSION_SET_ID:
            return {"detail": ADMINISTRATION_MESSAGE}, status.HTTP_400_BAD_REQUEST

        return None

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        row = self._find(int(self.location_id))
        if row is None:
            return "User permission does not exist", status.HTTP_404_NOT_FOUND

        refused = self._refused(request, row)
        if refused is not None:
            return refused

        with transaction.atomic():
            UserGroup.objects.filter(pk=row.pk).update(
                is_deleted=True, change_user=request.user, date_modified=timezone.now()
            )
            AuditService.record_delete(request, "user_group", row.pk)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[UserGroup]:
        results = self._list_queryset()

        # An id that is not a number can match nothing
        for parameter, field in (("user", "username_id"), ("group", "group_id"), ("permission_set", "permission_set_id")):
            value: Any = request.query_params.get(parameter)
            if value is None or value == "":
                continue
            results = results.filter(**{field: int(value)}) if str(value).isdigit() else results.none()

        return results.order_by(
            "username__first_name", "username__last_name", "username__username", "group__name", "permission_set__name", "pk"
        )

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        row = self._find(int(self.location_id))
        if row is None:
            return "User permission does not exist", status.HTTP_404_NOT_FOUND

        refused = self._refused(request, row)
        if refused is not None:
            return refused

        serializer = UserGroupUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        before = AuditService.snapshot(row)
        with transaction.atomic():
            row.group_leader = serializer.validated_data["group_leader"]
            row.change_user = request.user
            row.save()
            AuditService.record_update(request, "user_group", before, row)

        return UserGroupSerializer(self._list_queryset().get(pk=row.pk)).data, status.HTTP_200_OK
