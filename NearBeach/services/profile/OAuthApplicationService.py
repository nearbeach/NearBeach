"""Service for the signed-in user's own OAuth applications"""

from typing import Any, Dict

from django.db import transaction
from django.utils.translation import gettext_lazy as _
from oauth2_provider.generators import generate_client_secret  # type: ignore[import-untyped]
from oauth2_provider.models import get_application_model  # type: ignore[import-untyped]
from rest_framework import status

from NearBeach.serializers.profile.oauth_application_serializer import OAuthApplicationSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectId,
    ServiceResponse,
)
from NearBeach.utils.enums.audit_enums import AuditAction

DESTINATION = "oauth_application"
Application = get_application_model()


class OAuthApplicationService:
    """Create, list, edit, regenerate the secret of and delete OAuth applications owned by request.user"""

    @staticmethod
    def _owned(request: AuthenticatedRequest) -> Any:
        return Application.objects.filter(user=request.user)

    @classmethod
    def get_list(cls, request: AuthenticatedRequest) -> ServiceResponse:
        applications = cls._owned(request).order_by("id")
        return OAuthApplicationSerializer(applications, many=True).data, status.HTTP_200_OK

    @classmethod
    def create(cls, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = OAuthApplicationSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        secret = generate_client_secret()
        with transaction.atomic():
            # skip_authorization stays False - a user can never bypass the consent screen
            application = serializer.save(user=request.user, client_secret=secret, skip_authorization=False)
            AuditService.record_create(request, DESTINATION, application)

        data: Dict[str, Any] = dict(OAuthApplicationSerializer(application).data)
        data["client_secret"] = secret  # shown once - only a hash is stored
        return data, status.HTTP_201_CREATED

    @classmethod
    def update(cls, request: AuthenticatedRequest, pk: ObjectId) -> ServiceResponse:
        application = cls._owned(request).filter(pk=pk).first()
        if application is None:
            return {}, status.HTTP_404_NOT_FOUND

        serializer = OAuthApplicationSerializer(application, data=request.data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            before = AuditService.snapshot(application)
            serializer.save()
            AuditService.record_update(request, DESTINATION, before, application)

        return OAuthApplicationSerializer(application).data, status.HTTP_200_OK

    @classmethod
    def regenerate_secret(cls, request: AuthenticatedRequest, pk: ObjectId) -> ServiceResponse:
        application = cls._owned(request).filter(pk=pk).first()
        if application is None:
            return {}, status.HTTP_404_NOT_FOUND
        if application.client_type != Application.CLIENT_CONFIDENTIAL:
            return {"detail": str(_("Public applications have no client secret."))}, status.HTTP_400_BAD_REQUEST

        secret = generate_client_secret()
        with transaction.atomic():
            before = AuditService.snapshot(application)
            application.client_secret = secret
            application.save()
            AuditService.record_update(request, DESTINATION, before, application)

        return {"client_secret": secret}, status.HTTP_200_OK

    @classmethod
    def delete(cls, request: AuthenticatedRequest, pk: ObjectId) -> ServiceResponse:
        application = cls._owned(request).filter(pk=pk).first()
        if application is None:
            return {}, status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            application_id = application.pk
            # Deleting an application also deletes every token it has been given
            application.delete()
            AuditService.record_delete(request, DESTINATION, application_id)

        return {}, status.HTTP_204_NO_CONTENT
