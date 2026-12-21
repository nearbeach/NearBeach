"""Service for the administration Notification object (superuser only - the view enforces that)"""
from typing import Optional

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from rest_framework import status

from NearBeach.models.misc.misc import Notification
from NearBeach.serializers.notification_serializer import NotificationSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.enums.notification_enums import NotificationLocation


class NotificationService(ObjectServiceAbstraction):
    """Create, read, update and (soft) delete notifications, and find the ones to show right now"""

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = NotificationSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            created = serializer.save(change_user=request.user, creation_user=request.user)
            AuditService.record_create(request, "notification", created)

        return NotificationSerializer(created).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        notification = Notification.objects.filter(pk=self.location_id, is_deleted=False)
        if not notification.exists():
            return "Notification does not exist", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            notification.update(
                is_deleted=True,
                change_user=request.user,
                date_modified=timezone.now(),
            )
            AuditService.record_delete(request, "notification", self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself, so this returns the queryset rather than a ServiceResponse
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[Notification]:
        results = Notification.objects.filter(is_deleted=False)

        # Every word has to appear in the header or the message
        search = request.query_params.get("search", "") or ""
        for word in search.split():
            results = results.filter(Q(header__icontains=word) | Q(message__icontains=word))

        return results.order_by("header", "pk")

    @staticmethod
    def get_active(location: str) -> QuerySet[Notification]:
        """Notifications whose window covers now and that are meant for `location` (or for all of them)"""
        now = timezone.now()

        return Notification.objects.filter(
            is_deleted=False,
            start_date__lte=now,
            end_date__gte=now,
            location__in=[NotificationLocation.ALL_OPTIONS, location],
        ).order_by("start_date", "pk")

    def retrieve(self) -> ServiceResponse:
        notification = Notification.objects.filter(is_deleted=False, pk=self.location_id).first()
        if notification is None:
            return "Notification does not exist", status.HTTP_404_NOT_FOUND

        return NotificationSerializer(notification).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        notification = Notification.objects.filter(is_deleted=False, pk=self.location_id).first()
        if notification is None:
            return "Notification does not exist", status.HTTP_404_NOT_FOUND

        serializer = NotificationSerializer(notification, data=request.data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        before = AuditService.snapshot(notification)
        with transaction.atomic():
            updated = serializer.save(change_user=request.user)
            AuditService.record_update(request, "notification", before, updated)

        return NotificationSerializer(updated).data, status.HTTP_200_OK
