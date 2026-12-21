"""Service for administering permission sets"""
from typing import Optional

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework import status

from NearBeach.models.permission.permission_set import PermissionSet
from NearBeach.models.user import UserGroup
from NearBeach.serializers.administration.permission_set_serializer import PermissionSetSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.administration import (
    ADMINISTRATION_FIELDS,
    ADMINISTRATION_PERMISSION_SET_ID,
    levels_above_user,
)

PROTECTED_MESSAGE = "The Administration permission set can not be changed or deleted."


class PermissionSetService(ObjectServiceAbstraction):
    """Create, read, update and (soft) delete permission sets"""

    def _is_protected(self) -> bool:
        return int(self.location_id) == ADMINISTRATION_PERMISSION_SET_ID

    @staticmethod
    def _too_high(request: AuthenticatedRequest, wanted: dict, current: Optional[PermissionSet]) -> Optional[ServiceResponse]:
        """Refuse administration levels above the user's own - unchanged values on an existing set are fine"""
        changed = {
            field: level
            for field, level in wanted.items()
            if field in ADMINISTRATION_FIELDS and (current is None or getattr(current, field) != level)
        }
        too_high = levels_above_user(request.user, changed)
        if too_high:
            return {"detail": f"You can not grant more than your own level for: {', '.join(too_high)}."}, status.HTTP_400_BAD_REQUEST

        return None

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = PermissionSetSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        refused = self._too_high(request, dict(serializer.validated_data), None)
        if refused is not None:
            return refused

        with transaction.atomic():
            created = serializer.save(change_user=request.user, creation_user=request.user)
            AuditService.record_create(request, "permission_set", created)

        return PermissionSetSerializer(created).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        permission_set = PermissionSet.objects.filter(pk=self.location_id, is_deleted=False)
        if not permission_set.exists():
            return "Permission set does not exist", status.HTTP_404_NOT_FOUND
        if self._is_protected():
            return {"detail": PROTECTED_MESSAGE}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            permission_set.update(is_deleted=True, change_user=request.user, date_modified=timezone.now())

            # Nobody holds a deleted permission set
            UserGroup.objects.filter(permission_set_id=self.location_id, is_deleted=False).update(
                is_deleted=True, change_user=request.user, date_modified=timezone.now()
            )
            AuditService.record_delete(request, "permission_set", self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[PermissionSet]:
        results = PermissionSet.objects.filter(is_deleted=False)

        search = request.query_params.get("search", "") or ""
        for word in search.split():
            results = results.filter(name__icontains=word)

        return results.order_by("name", "pk")

    def retrieve(self) -> ServiceResponse:
        permission_set = PermissionSet.objects.filter(is_deleted=False, pk=self.location_id).first()
        if permission_set is None:
            return "Permission set does not exist", status.HTTP_404_NOT_FOUND

        return PermissionSetSerializer(permission_set).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        permission_set = PermissionSet.objects.filter(is_deleted=False, pk=self.location_id).first()
        if permission_set is None:
            return "Permission set does not exist", status.HTTP_404_NOT_FOUND
        if self._is_protected():
            return {"detail": PROTECTED_MESSAGE}, status.HTTP_400_BAD_REQUEST

        serializer = PermissionSetSerializer(permission_set, data=request.data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        refused = self._too_high(request, dict(serializer.validated_data), permission_set)
        if refused is not None:
            return refused

        before = AuditService.snapshot(permission_set)
        with transaction.atomic():
            updated = serializer.save(change_user=request.user)
            AuditService.record_update(request, "permission_set", before, updated)

        return PermissionSetSerializer(updated).data, status.HTTP_200_OK
