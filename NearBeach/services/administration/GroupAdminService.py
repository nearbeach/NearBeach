"""Service for administering groups (the groups themselves - GroupService handles groups on an object)"""
from typing import Optional

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework import status

from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.permission.group import Group
from NearBeach.models.user import UserGroup
from NearBeach.serializers.administration.group_serializer import GroupAdminSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.administration import ADMINISTRATION_GROUP_ID
from NearBeach.utils.initial_data_cache import clear_initial_data_cache

PROTECTED_MESSAGE = "The Administration group can not be changed or deleted."


class GroupAdminService(ObjectServiceAbstraction):
    """Create, read, update and (soft) delete groups"""

    def _is_protected(self) -> bool:
        return int(self.location_id) == ADMINISTRATION_GROUP_ID

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = GroupAdminSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            created = serializer.save(change_user=request.user, creation_user=request.user)
            AuditService.record_create(request, "group", created)
        clear_initial_data_cache()

        return GroupAdminSerializer(created).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        group = Group.objects.filter(pk=self.location_id, is_deleted=False).first()
        if group is None:
            return "Group does not exist", status.HTTP_404_NOT_FOUND
        if self._is_protected():
            return {"detail": PROTECTED_MESSAGE}, status.HTTP_400_BAD_REQUEST

        now = timezone.now()
        with transaction.atomic():
            Group.objects.filter(pk=group.pk).update(is_deleted=True, change_user=request.user, date_modified=now)

            # Groups under this one move up a level, rather than pointing at a deleted group
            for child in Group.objects.filter(parent_group_id=group.pk, is_deleted=False):
                before = AuditService.snapshot(child)
                child.parent_group_id = group.parent_group_id
                child.change_user = request.user
                child.save()
                AuditService.record_update(request, "group", before, child)

            # Nothing is left attached to a deleted group - what it could access and who was in it
            ObjectAssignment.objects.filter(group_id=group.pk, is_deleted=False).update(
                is_deleted=True, change_user=request.user, date_modified=now
            )
            UserGroup.objects.filter(group_id=group.pk, is_deleted=False).update(
                is_deleted=True, change_user=request.user, date_modified=now
            )
            AuditService.record_delete(request, "group", group.pk)
        clear_initial_data_cache()

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[Group]:
        results = Group.objects.filter(is_deleted=False).select_related("parent_group")

        search = request.query_params.get("search", "") or ""
        for word in search.split():
            results = results.filter(name__icontains=word)

        return results.order_by("name", "pk")

    def retrieve(self) -> ServiceResponse:
        group = Group.objects.filter(is_deleted=False, pk=self.location_id).select_related("parent_group").first()
        if group is None:
            return "Group does not exist", status.HTTP_404_NOT_FOUND

        return GroupAdminSerializer(group).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        group = Group.objects.filter(is_deleted=False, pk=self.location_id).first()
        if group is None:
            return "Group does not exist", status.HTTP_404_NOT_FOUND
        if self._is_protected():
            return {"detail": PROTECTED_MESSAGE}, status.HTTP_400_BAD_REQUEST

        serializer = GroupAdminSerializer(group, data=request.data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        before = AuditService.snapshot(group)
        with transaction.atomic():
            updated = serializer.save(change_user=request.user)
            AuditService.record_update(request, "group", before, updated)
        clear_initial_data_cache()

        return GroupAdminSerializer(updated).data, status.HTTP_200_OK
