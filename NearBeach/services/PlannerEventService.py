"""Service to create, read, update and delete a user's planner events"""

from datetime import timezone as dt_timezone
from typing import Optional

from django.db import transaction
from django.db.models import Prefetch, QuerySet
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status

from NearBeach.models.calendar_sync import PlannerEventSync
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.serializers.planner_event_serializer import PlannerEventSerializer
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.calendar_sync.CalendarSyncService import CalendarSyncService


class PlannerEventService(ObjectServiceAbstraction):
    """
    Planner events belong to one user, so there is no group or permission-set check here - every query is
    filtered to `owner=request.user`. Access to the linked object is checked by the serializer.
    """

    @staticmethod
    def _base_queryset(request: AuthenticatedRequest) -> QuerySet[PlannerEvent]:
        """The user's own, undeleted events with everything the serializer reads already loaded"""
        return (
            PlannerEvent.objects.filter(is_deleted=False, owner=request.user)
            .select_related("project", "task", "requirement", "requirement_item")
            .prefetch_related(
                "invitees",
                Prefetch(
                    "calendar_sync",
                    queryset=PlannerEventSync.objects.filter(is_deleted=False),
                    to_attr="live_syncs",
                ),
            )
        )

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Book a new block of time for the user"""
        serializer = PlannerEventSerializer(
            data=request.data,
            context={"request": request, "method": "POST"},
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            created = serializer.save(
                owner=request.user,
                change_user=request.user,
                creation_user=request.user,
            )
            AuditService.record_create(request, self.destination, created)
            CalendarSyncService.event_changed(created.pk)

        if created.send_invite:
            # TODO: send the calendar invite (.ics attached, via AsyncEmailService) to created.invitees
            pass

        return PlannerEventSerializer(self._base_queryset(request).get(pk=created.pk)).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest, object_id: Optional[int] = None) -> ServiceResponse:
        """Soft delete one of the user's events"""
        event_results = self._base_queryset(request).filter(pk=self.location_id)
        if not event_results.exists():
            return "Planner event does not exist", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            PlannerEvent.objects.filter(pk=self.location_id).update(
                is_deleted=True,
                change_user=request.user,
                date_modified=timezone.now(),
            )
            AuditService.record_delete(request, self.destination, self.location_id)
            CalendarSyncService.event_changed(int(self.location_id))

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        """
        The user's events overlapping `?start=` and `?end=` (ISO 8601 date times), ordered by start. Both
        are required so a calendar can never pull the user's whole history.
        """
        start = parse_datetime(request.query_params.get("start", ""))
        end = parse_datetime(request.query_params.get("end", ""))
        if start is None or end is None:
            return "start and end are required, as ISO 8601 date times", status.HTTP_400_BAD_REQUEST
        if end <= start:
            return "end must be after start", status.HTTP_400_BAD_REQUEST

        # Naive values are read as UTC, matching TIME_ZONE
        if timezone.is_naive(start):
            start = timezone.make_aware(start, dt_timezone.utc)
        if timezone.is_naive(end):
            end = timezone.make_aware(end, dt_timezone.utc)

        event_results = self._base_queryset(request).filter(
            start_date__lt=end,
            end_date__gt=start,
        )
        return PlannerEventSerializer(event_results, many=True).data, status.HTTP_200_OK

    def retrieve(self, request: AuthenticatedRequest) -> ServiceResponse:
        event = self._base_queryset(request).filter(pk=self.location_id).first()
        if event is None:
            return "Planner event does not exist", status.HTTP_404_NOT_FOUND

        return PlannerEventSerializer(event).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest, object_id: Optional[int] = None) -> ServiceResponse:
        """Change one of the user's events - send only the fields to change"""
        event = self._base_queryset(request).filter(pk=self.location_id).first()
        if event is None:
            return "Planner event does not exist", status.HTTP_404_NOT_FOUND

        serializer = PlannerEventSerializer(
            event,
            data=request.data,
            context={"request": request, "method": "PATCH"},
            partial=True,
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            # Lock the row first, then snapshot, so the audit records the state actually replaced
            locked = PlannerEvent.objects.select_for_update().get(pk=self.location_id)
            serializer.instance = locked
            before = AuditService.snapshot(locked)
            saved = serializer.save(change_user=request.user)
            AuditService.record_update(request, self.destination, before, saved)
            CalendarSyncService.event_changed(saved.pk)

        if saved.send_invite:
            # TODO: send the calendar invite (.ics attached, via AsyncEmailService) to saved.invitees
            # (and an updated invite when the time changed)
            pass

        return PlannerEventSerializer(self._base_queryset(request).get(pk=saved.pk)).data, status.HTTP_200_OK
