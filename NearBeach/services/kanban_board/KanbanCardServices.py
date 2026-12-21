from typing import Any, Dict

from rest_framework import status

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import QuerySet, Q, F, Max
from django.utils import timezone

from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.user import UserGroup, Group
from NearBeach.serializers.kanban_board.kanban_card_serializer import KanbanCardSerializer
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.AuditService import AuditService


# The objects a card can be linked to. A requirement item has no group of its own - its requirement holds the access
LINKABLE_OBJECTS = ("project", "task", "requirement", "requirement_item")
ACCESS_OBJECT = {"requirement_item": "requirement"}


class KanbanCardService(ObjectServiceAbstraction):
    """Service to help create, read, update, and delete kanban_card objects"""

    @staticmethod
    def _user_can_access(request: AuthenticatedRequest, object_type: str, linked_object: Any) -> bool:
        """The user shares a group with the object (superusers always can)"""
        if request.user.is_superuser:
            return True

        access_type = ACCESS_OBJECT.get(object_type, object_type)
        access_object = getattr(linked_object, access_type) if access_type != object_type else linked_object

        return ObjectAssignment.objects.filter(
            is_deleted=False,
            **{access_type: access_object},
            group_id__in=UserGroup.objects.filter(
                is_deleted=False,
                username=request.user,
            ).values("group_id"),
        ).exists()

    @staticmethod
    def _column_and_level_on_board(board_id: int | str, validated_data: Any) -> bool:
        """The column and level a card is placed in must belong to the card's own board"""
        column = validated_data.get("kanban_column")
        level = validated_data.get("kanban_level")

        return all(
            placement is None or placement.kanban_board_id == int(board_id)
            for placement in (column, level)
        )

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Method for creating a new kanban_card - optionally linked to a project, task, requirement or item"""
        data: Dict[str, Any] = dict(request.data)

        # A card links to one object at most
        linked_types = [name for name in LINKABLE_OBJECTS if data.get(name) not in (None, "")]
        if len(linked_types) > 1:
            return "A card can only link to one object", status.HTTP_400_BAD_REQUEST

        # A linked card borrows the object's title when it has none of its own
        linked_object = None
        if linked_types:
            object_type = linked_types[0]
            linked_object = self.object_dict[object_type].filter(pk=data[object_type], is_deleted=False).first()
            if linked_object is None:
                return "Object does not exist", status.HTTP_404_NOT_FOUND

            if not self._user_can_access(request, object_type, linked_object):
                return "User does not have access to the object they are linking to", status.HTTP_403_FORBIDDEN

            if KanbanCard.objects.filter(
                is_deleted=False,
                kanban_board_id=int(self.parent_id),
                **{object_type: linked_object},
            ).exists():
                return "Object is already on this kanban board", status.HTTP_400_BAD_REQUEST

            data.setdefault("title", linked_object.title)

        serializer = KanbanCardSerializer(
            context={
                "request": request,
                "method": "POST",
            },
            data=data,
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        if not self._column_and_level_on_board(self.parent_id, serializer.validated_data):
            return "Column and level must belong to the card's kanban board", status.HTTP_400_BAD_REQUEST

        # Copy across what the object knows
        extra: Dict[str, Any] = {}
        if linked_object is not None:
            if "description" not in data:
                extra["description"] = linked_object.description
            if "priority" not in data and hasattr(linked_object, "priority"):
                extra["priority"] = linked_object.priority

        # Get max sort order for card placement
        max_sort_number = KanbanCard.objects.filter(
            kanban_board_id=int(self.parent_id),
            is_deleted=False,
        ).aggregate(max_sort_number=Max("sort_number"))["max_sort_number"]
        if max_sort_number is None:
            max_sort_number = 0
        else:
            max_sort_number += 1

        # Create the kanban_card - and its audit entry in the same transaction
        with transaction.atomic():
            created_kanban_card = serializer.save(
                kanban_board_id=int(self.parent_id),
                change_user=request.user,
                creation_user=request.user,
                sort_number=max_sort_number,
                **extra,
            )
            AuditService.record_create(request, self.destination, created_kanban_card)

        # Re-serialize the created kanban_card so it is in the same shape for the user
        serializer = KanbanCardSerializer(created_kanban_card, many=False)

        return serializer.data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        kanban_card = KanbanCard.objects.filter(
            pk=self.location_id,
            is_deleted=False,
            kanban_board_id=int(self.parent_id),
        )

        if len(kanban_card) == 0:
            return "KanbanCard does not exist", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            kanban_card.update(
                is_deleted=True,
                change_user=request.user,
                date_modified=timezone.now(),
            )
            AuditService.record_delete(request, "kanban_card", self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself, so this returns the queryset rather than a ServiceResponse
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[KanbanCard]:
        # Access is decided by the board (the view has already checked it) - cards have no group of their own
        kanban_card_results = KanbanCard.objects.filter(
            is_deleted=False,
            is_archived=False,
            kanban_board_id=int(self.parent_id),
        ).select_related(
            "kanban_column",
            "kanban_level",
            "project",
            "project__organisation",
            "project__status",
            "task",
            "task__organisation",
            "task__status",
            "requirement",
            "requirement_item",
        ).order_by("sort_number", "id")

        # Filter by search parameter in the query string
        search = request.query_params.get("search", None)
        if search is not None:
            # Translate search to id
            search_id = int(search) if str.isdigit(search) else None

            # Apply search filter
            kanban_card_results = kanban_card_results.filter(
                Q(title__icontains=search) | Q(id=search_id)
            )

        # A card is closed when it sits in a column whose property is Closed
        show_closed = request.query_params.get("show_closed", None)
        if not show_closed == "true":
            kanban_card_results = kanban_card_results.exclude(
                kanban_column__property="Closed",
            )

        return kanban_card_results

    def retrieve(self, request: AuthenticatedRequest) -> ServiceResponse:
        kanban_card_results = KanbanCard.objects.filter(
            is_archived=False,
            is_deleted=False,
            kanban_board_id=int(self.parent_id),
            pk=self.location_id,
        ).first()
        if kanban_card_results is None:
            return "KanbanCard does not exist", status.HTTP_404_NOT_FOUND

        # Get assigned object
        object_assignments = ObjectAssignment.objects.filter(
            is_deleted=False,
            kanban_card_id=int(self.location_id),
        )

        # Define groups list
        # group_list and user_list are extra attributes the serializer reads
        kanban_card_results.group_list = Group.objects.filter(
            is_deleted=False,
            id__in=object_assignments.filter(
                group_id__isnull=False,
            ).values("group_id"),
        )

        # Define user list
        kanban_card_results.user_list = User.objects.filter(
            pk__in=object_assignments.filter(
                assigned_user__isnull=False,
            ).values("assigned_user_id"),
        ).annotate(profile_picture=F("userprofilepicture__document_id__key"))

        # Append extra data

        # Create the serializer
        serializer = KanbanCardSerializer(
            kanban_card_results,
            context={
                "request": request,
                "method": "GET",
            },
        )

        return serializer.data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        # Get kanban_card
        kanban_card = KanbanCard.objects.filter(
            is_deleted=False,
            pk=self.location_id,
            kanban_board_id=int(self.parent_id),
        ).first()
        if kanban_card is None:
            return "KanbanCard does not exist", status.HTTP_404_NOT_FOUND

        # Setup serializer
        serializer = KanbanCardSerializer(
            kanban_card,
            data=request.data,
            context={
                "request": request,
                "method": "PATCH",
            },
            partial=True,
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        if not self._column_and_level_on_board(self.parent_id, serializer.validated_data):
            return "Column and level must belong to the card's kanban board", status.HTTP_400_BAD_REQUEST

        # Make sure we update the change user, and log what changed in the same transaction
        with transaction.atomic():
            # Lock the row first, then snapshot, so the audit records the state actually replaced
            # (select_for_update is a no-op on SQLite)
            kanban_card = KanbanCard.objects.select_for_update().get(pk=self.location_id)
            serializer.instance = kanban_card
            before = AuditService.snapshot(kanban_card)

            # Dropping a card onto an occupied position pushes the cards at and after that position down one
            new_column = serializer.validated_data.get("kanban_column", kanban_card.kanban_column)
            new_level = serializer.validated_data.get("kanban_level", kanban_card.kanban_level)
            new_sort_number = serializer.validated_data.get("sort_number")
            if new_sort_number is not None:
                KanbanCard.objects.filter(
                    is_deleted=False,
                    kanban_board_id=int(self.parent_id),
                    kanban_column=new_column,
                    kanban_level=new_level,
                    sort_number__gte=new_sort_number,
                ).exclude(pk=self.location_id).update(sort_number=F("sort_number") + 1)

            serializer.save(change_user=request.user)
            AuditService.record_update(request, "kanban_card", before, kanban_card)

        # Respond in the same nested shape the board loads
        kanban_card.refresh_from_db()
        response_serializer = KanbanCardSerializer(
            kanban_card,
            context={
                "request": request,
                "method": "GET",
            },
        )

        return response_serializer.data, status.HTTP_200_OK
