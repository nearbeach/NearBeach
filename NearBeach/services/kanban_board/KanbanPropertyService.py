"""Service for the columns and levels of a kanban board - they behave the same, a column also has a property."""

from typing import Any, Type, Union

from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework import serializers, status

from NearBeach.models.kanban_board.kanban_board import KanbanColumn, KanbanLevel
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.serializers.kanban_board.kanban_column_serializer import KanbanColumnSerializer
from NearBeach.serializers.kanban_board.kanban_level_serializer import KanbanLevelSerializer
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectId,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.AuditService import AuditService

KanbanProperty = Union[KanbanColumn, KanbanLevel]


class KanbanPropertyService(ObjectServiceAbstraction):
    """Create, edit, re-order and delete the columns (destination "kanban_column") or levels ("kanban_level")

    parent_id is always the kanban board's id, location_id the column or level being changed.
    """

    def __init__(self, destination: str, location_id: ObjectId, parent_id: ObjectId = 0) -> None:
        super().__init__(destination, location_id, parent_id)
        self.model: Type[Any] = KanbanColumn if destination == "kanban_column" else KanbanLevel
        self.serializer_class: Type[serializers.ModelSerializer[Any]] = (
            KanbanColumnSerializer if destination == "kanban_column" else KanbanLevelSerializer
        )
        # The field on KanbanCard that points at this kind of property
        self.card_field = f"{destination}_id"

    def _queryset(self) -> Any:
        return self.model.objects.filter(is_deleted=False, kanban_board_id=self.parent_id)

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # New items go on the end
        max_sort_number = self._queryset().aggregate(max_sort_number=Max("sort_number"))["max_sort_number"]
        sort_number = 0 if max_sort_number is None else max_sort_number + 1

        with transaction.atomic():
            created = serializer.save(
                kanban_board_id=self.parent_id,
                sort_number=sort_number,
                change_user=request.user,
                creation_user=request.user,
            )
            AuditService.record_create(request, self.destination, created)

        return self.serializer_class(created).data, status.HTTP_201_CREATED

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        instance = self._queryset().filter(pk=self.location_id).first()
        if instance is None:
            return f"{self.destination} does not exist", status.HTTP_404_NOT_FOUND

        if not isinstance(request.data, dict):
            return "Request body must be an object", status.HTTP_400_BAD_REQUEST

        # Order is only changed through resort
        data = {key: value for key, value in request.data.items() if key != "sort_number"}
        serializer = self.serializer_class(instance, data=data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            instance = self.model.objects.select_for_update().get(pk=self.location_id)
            serializer.instance = instance
            before = AuditService.snapshot(instance)
            serializer.save(change_user=request.user)
            AuditService.record_update(request, self.destination, before, instance)

        return self.serializer_class(instance).data, status.HTTP_200_OK

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Soft delete. Cards in it move to ?destination=<id>, or are removed when no destination is given."""
        instance = self._queryset().filter(pk=self.location_id).first()
        if instance is None:
            return f"{self.destination} does not exist", status.HTTP_404_NOT_FOUND

        # A board always needs at least one column and one level
        if self._queryset().count() <= 1:
            return f"A kanban board needs at least one {self.destination}", status.HTTP_400_BAD_REQUEST

        destination_raw = request.query_params.get("destination", None)
        destination_id = None
        if destination_raw is not None:
            if not destination_raw.isdigit() or int(destination_raw) == self.location_id:
                return "Invalid destination", status.HTTP_400_BAD_REQUEST
            destination_id = int(destination_raw)
            if not self._queryset().filter(pk=destination_id).exists():
                return "Invalid destination", status.HTTP_400_BAD_REQUEST

        cards = KanbanCard.objects.filter(
            is_deleted=False,
            kanban_board_id=int(self.parent_id),
            **{self.card_field: self.location_id},
        )

        with transaction.atomic():
            if destination_id is None:
                cards.update(is_deleted=True, change_user=request.user, date_modified=timezone.now())
            else:
                cards.update(
                    **{self.card_field: destination_id},
                    change_user=request.user,
                    date_modified=timezone.now(),
                )

            self.model.objects.filter(pk=self.location_id).update(
                is_deleted=True,
                change_user=request.user,
                date_modified=timezone.now(),
            )
            AuditService.record_delete(request, self.destination, self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        return self.serializer_class(self._queryset().order_by("sort_number", "id"), many=True).data, status.HTTP_200_OK

    def resort(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Re-index the board's items to match the ids in request.data["order"]"""
        if not isinstance(request.data, dict):
            return "order must be a list of ids", status.HTTP_400_BAD_REQUEST

        order = request.data.get("order", None)
        if not isinstance(order, list) or not all(isinstance(item, int) for item in order):
            return "order must be a list of ids", status.HTTP_400_BAD_REQUEST

        items = {item.pk: item for item in self._queryset()}
        if len(order) != len(set(order)) or set(order) != set(items.keys()):
            return "order must list every item on the board exactly once", status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            for index, item_id in enumerate(order):
                item = items[item_id]
                if item.sort_number == index:
                    continue
                before = AuditService.snapshot(item)
                item.sort_number = index
                item.change_user = request.user
                item.save()
                AuditService.record_update(request, self.destination, before, item)

        return self.serializer_class(self._queryset().order_by("sort_number", "id"), many=True).data, status.HTTP_200_OK
