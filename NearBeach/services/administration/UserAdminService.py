"""Service for administering users"""
from typing import Any, Dict, Optional

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q, QuerySet
from rest_framework import status

from NearBeach.serializers.administration.user_serializer import UserAdminSerializer, UserPasswordSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.enums.audit_enums import AuditAction

ONLY_SUPERUSERS = "Only a superuser can do this."


class UserAdminService(ObjectServiceAbstraction):
    """Create, read and update users. They are deactivated, never deleted."""

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = UserAdminSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        if serializer.validated_data.get("is_superuser") and not request.user.is_superuser:
            return {"detail": ONLY_SUPERUSERS}, status.HTTP_403_FORBIDDEN

        with transaction.atomic():
            created = serializer.save()
            AuditService.record_create(request, "user", created)

        return UserAdminSerializer(created).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        return {"detail": "Users can not be deleted - deactivate them instead."}, status.HTTP_405_METHOD_NOT_ALLOWED

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[User]:
        results = User.objects.all()

        is_active = request.query_params.get("is_active")
        if is_active in ("true", "false"):
            results = results.filter(is_active=is_active == "true")

        search = request.query_params.get("search", "") or ""
        for word in search.split():
            condition = (
                Q(username__icontains=word)
                | Q(first_name__icontains=word)
                | Q(last_name__icontains=word)
                | Q(email__icontains=word)
            )
            if word.isdigit():
                condition |= Q(pk=int(word))
            results = results.filter(condition)

        return results.order_by("first_name", "last_name", "username", "pk")

    def retrieve(self) -> ServiceResponse:
        user = User.objects.filter(pk=self.location_id).first()
        if user is None:
            return "User does not exist", status.HTTP_404_NOT_FOUND

        return UserAdminSerializer(user).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        user = User.objects.filter(pk=self.location_id).first()
        if user is None:
            return "User does not exist", status.HTTP_404_NOT_FOUND

        # Superusers are looked after by superusers
        if user.is_superuser and not request.user.is_superuser:
            return {"detail": ONLY_SUPERUSERS}, status.HTTP_403_FORBIDDEN

        serializer = UserAdminSerializer(user, data=request.data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        refused = self._check_changes(request, user, serializer.validated_data)
        if refused is not None:
            return refused

        before = AuditService.snapshot(user)
        with transaction.atomic():
            updated = serializer.save()
            AuditService.record_update(request, "user", before, updated)

        return UserAdminSerializer(updated).data, status.HTTP_200_OK

    @staticmethod
    def _check_changes(request: AuthenticatedRequest, user: User, changes: Dict[str, Any]) -> Optional[ServiceResponse]:
        """The rules about who may change what - None when the change is allowed"""
        if "is_superuser" in changes and changes["is_superuser"] != user.is_superuser and not request.user.is_superuser:
            return {"detail": ONLY_SUPERUSERS}, status.HTTP_403_FORBIDDEN

        # Nobody locks themselves out of the administration
        if user.pk == request.user.pk:
            if changes.get("is_active") is False:
                return {"detail": "You can not deactivate your own account."}, status.HTTP_400_BAD_REQUEST
            if changes.get("is_superuser") is False:
                return {"detail": "You can not remove your own superuser status."}, status.HTTP_400_BAD_REQUEST

        return None

    def reset_password(self, request: AuthenticatedRequest) -> ServiceResponse:
        user = User.objects.filter(pk=self.location_id).first()
        if user is None:
            return "User does not exist", status.HTTP_404_NOT_FOUND
        if user.is_superuser and not request.user.is_superuser:
            return {"detail": ONLY_SUPERUSERS}, status.HTTP_403_FORBIDDEN

        serializer = UserPasswordSerializer(data=request.data, context={"user": user})
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            user.set_password(serializer.validated_data["password"])
            user.save(update_fields=["password"])

            # The password itself is never logged, only that it changed
            AuditService.record(
                request,
                "user",
                user.pk,
                str(AuditAction.UPDATE),
                {"password": {"old": "***", "new": "***"}},
                "Password reset",
            )

        # Changing a password ends the user's sessions - keep an administrator who reset their own signed in
        if user.pk == request.user.pk:
            update_session_auth_hash(getattr(request, "_request", request), user)

        return {}, status.HTTP_204_NO_CONTENT
