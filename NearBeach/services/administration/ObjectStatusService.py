"""Service for administering the statuses an object can be in (project, task, requirement, requirement item)"""
from typing import Any, Dict, List, Optional, cast

from django.db import models, transaction
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import status

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.project import ListOfProjectStatus, Project
from NearBeach.models.requirement.requirement import ListOfRequirementStatus, Requirement
from NearBeach.models.requirement.requirement_item import ListOfRequirementItemStatus, RequirementItem
from NearBeach.models.task import ListOfTaskStatus, Task
from NearBeach.serializers.administration.object_status_serializer import (
    ObjectStatusAdminSerializer,
    ObjectStatusResortSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.enums.audit_enums import AuditAction
from NearBeach.utils.enums.status_enums import ObjectHigherOrderStatus
from NearBeach.utils.initial_data_cache import clear_initial_data_cache

# destination -> (the table of statuses, the table of objects that hold one)
STATUS_TABLES: Dict[str, tuple[Any, Any]] = {
    "project": (ListOfProjectStatus, Project),
    "requirement": (ListOfRequirementStatus, Requirement),
    "requirement_item": (ListOfRequirementItemStatus, RequirementItem),
    "task": (ListOfTaskStatus, Task),
}

AUDIT_BATCH_SIZE = 500


class ObjectStatusService(ObjectServiceAbstraction):
    """
    Create, read, update, reorder and delete the statuses of one kind of object.

    `destination` is the kind of object ("project", "task", ...) and `location_id` the status. Deleting a status
    moves every object in it to another status first, so no object is ever left in a deleted one. New objects start
    in the first status, so the order matters.
    """

    def __init__(self, destination: str, location_id: Any) -> None:
        super().__init__(destination, location_id)
        self.model: Any
        self.object_model: Any
        self.model, self.object_model = STATUS_TABLES[destination]
        # Statuses are audited under their own name, so they are not mistaken for the objects that use them
        self.audit_destination = f"{destination}_status"

    def _queryset(self) -> models.QuerySet:
        return self.model.objects.filter(is_deleted=False)

    def _serializer(self, instance: Any = None, **kwargs: Any) -> ObjectStatusAdminSerializer:
        return ObjectStatusAdminSerializer(instance, context={"model": self.model, "instance": instance}, **kwargs)

    def _counted(self, queryset: models.QuerySet) -> models.QuerySet:
        """Annotate each status with how many live objects are in it, in the one query"""
        in_status = (
            self.object_model.objects.filter(is_deleted=False, status_id=models.OuterRef("pk"))
            .order_by()
            .values("status_id")
            .annotate(total=models.Count("pk"))
            .values("total")
        )

        return queryset.annotate(object_count=Coalesce(models.Subquery(in_status), 0))

    def _ordered(self) -> models.QuerySet:
        return self._counted(self._queryset()).order_by("sort_order", "pk")

    def _one(self, pk: Any) -> Any:
        """A live status, with its object count - None when there is not one"""
        return self._counted(self._queryset()).filter(pk=pk).first()

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = self._serializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            last = self._queryset().aggregate(highest=models.Max("sort_order"))["highest"]
            created = self.model.objects.create(
                status=serializer.validated_data["status"],
                higher_order_status=serializer.validated_data.get("higher_order_status", ObjectHigherOrderStatus.NORMAL),
                # At the end of the list
                sort_order=0 if last is None else last + 1,
                change_user=request.user,
                creation_user=request.user,
            )
            AuditService.record_create(request, self.audit_destination, created)
        clear_initial_data_cache()

        return self._serializer(self._one(created.pk)).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest, object_id: Optional[int] = None) -> ServiceResponse:
        """Soft delete. The objects in it move to the status in `?migration_status=<id>`, which is required."""
        doomed = self._queryset().filter(pk=self.location_id).first()
        if doomed is None:
            return "Status does not exist", status.HTTP_404_NOT_FOUND

        # Objects always need somewhere to be
        if self._queryset().count() <= 1:
            return {"detail": "There has to be at least one status."}, status.HTTP_400_BAD_REQUEST

        raw = request.query_params.get("migration_status", None)
        if raw is None or not str(raw).isdigit():
            return {"detail": "Choose the status the objects move to."}, status.HTTP_400_BAD_REQUEST
        target = self._queryset().filter(pk=int(raw)).exclude(pk=doomed.pk).first()
        if target is None:
            return {"detail": "That is not a status the objects can move to."}, status.HTTP_400_BAD_REQUEST

        now = timezone.now()
        with transaction.atomic():
            migrated = self._migrate_objects(request, doomed, target, now)
            self.model.objects.filter(pk=doomed.pk).update(is_deleted=True, change_user=request.user, date_modified=now)
            AuditService.record_delete(request, self.audit_destination, doomed.pk)
        clear_initial_data_cache()

        return {"migrated": migrated}, status.HTTP_200_OK

    def _migrate_objects(self, request: AuthenticatedRequest, doomed: Any, target: Any, now: Any) -> int:
        """Move every object from one status to another, and leave an audit row on each live object"""
        holders = self.object_model.objects.filter(status_id=doomed.pk)
        live_ids: List[int] = list(holders.filter(is_deleted=False).values_list("pk", flat=True))
        migrated: int = holders.update(status_id=target.pk, change_user=request.user, date_modified=now)

        is_closing = target.higher_order_status == ObjectHigherOrderStatus.CLOSED
        action = AuditAction.CLOSE if is_closing else AuditAction.STATUS_CHANGE
        summary = str(_("Closed") if is_closing else _("Status changed"))
        AuditLog.objects.bulk_create(
            [
                AuditLog(
                    user=request.user,
                    username=request.user.get_username(),
                    object_type=self.destination,
                    object_id=object_id,
                    action=str(action),
                    summary=summary,
                    changes={"status": {"old": doomed.status, "new": target.status}},
                    ip_address=AuditService._ip_address(request),
                )
                for object_id in live_ids
            ],
            batch_size=AUDIT_BATCH_SIZE,
        )

        return migrated

    # The list is short (a handful of statuses), so it is not paginated
    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        return self._serializer(self._ordered(), many=True).data, status.HTTP_200_OK

    def resort(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Re-index the statuses to match `order` - it has to list every status exactly once"""
        serializer = ObjectStatusResortSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        order = serializer.validated_data["order"]
        items = {item.pk: item for item in self._queryset()}
        if len(order) != len(set(order)) or set(order) != set(items):
            return {"detail": "The order has to list every status exactly once."}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            for index, item_id in enumerate(order):
                item = items[item_id]
                if item.sort_order == index:
                    continue
                before = AuditService.snapshot(item)
                item.sort_order = index
                item.change_user = request.user
                item.save()
                AuditService.record_update(request, self.audit_destination, before, item)
        clear_initial_data_cache()

        return self._serializer(self._ordered(), many=True).data, status.HTTP_200_OK

    def retrieve(self) -> ServiceResponse:
        item = self._one(self.location_id)
        if item is None:
            return "Status does not exist", status.HTTP_404_NOT_FOUND

        return self._serializer(item).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest, object_id: Optional[int] = None) -> ServiceResponse:
        item = self._queryset().filter(pk=self.location_id).first()
        if item is None:
            return "Status does not exist", status.HTTP_404_NOT_FOUND

        # The order only changes through resort
        data = {key: value for key, value in cast(Any, request.data).items() if key != "sort_order"}
        serializer = self._serializer(item, data=data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        before = AuditService.snapshot(item)
        with transaction.atomic():
            for field, value in serializer.validated_data.items():
                setattr(item, field, value)
            item.change_user = request.user
            item.save()
            AuditService.record_update(request, self.audit_destination, before, item, status_is_a_name=True)
        clear_initial_data_cache()

        return self._serializer(self._one(item.pk)).data, status.HTTP_200_OK
