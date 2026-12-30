from typing import Any

from django.db import transaction
from django.db.models import Exists, IntegerField, OuterRef, Q, QuerySet, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status

from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.project import Project
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.task import Task
from NearBeach.models.sprint.sprint_object_assignment import SprintObjectAssignment
from NearBeach.models.sprint.sprint import Sprint
from NearBeach.models.user import UserGroup
from NearBeach.serializers.sprint_serializer import (
    SprintCreateSerializer,
    SprintDetailSerializer,
    SprintSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.sprint.SprintMemberService import SprintMemberService
from NearBeach.utils.enums.status_enums import ObjectHigherOrderStatus, SprintStatus
from NearBeach.utils.permission_cache import get_object_permission


def _points(closed_only: bool) -> Any:
    """Sum of the story points of a sprint's live members (one correlated subquery per member type, no per-row query)"""
    total: Any = Value(0, output_field=IntegerField())
    for model, column in ((Task, "task_id"), (Project, "project_id"), (RequirementItem, "requirement_item_id")):
        members = model.objects.filter(
            is_deleted=False,
            pk__in=SprintObjectAssignment.objects.filter(
                is_deleted=False, sprint_id=OuterRef(OuterRef("pk")), **{f"{column}__isnull": False}
            ).values(column),
        )
        if closed_only:
            members = members.filter(status__higher_order_status=ObjectHigherOrderStatus.CLOSED)
        summed = members.annotate(_group=Value(1)).values("_group").annotate(points=Sum("story_point")).values("points")
        total = total + Coalesce(Subquery(summed, output_field=IntegerField()), 0)
    return total


class SprintService(ObjectServiceAbstraction):
    """Service to help create, read, update, delete sprint objects

    A sprint belongs to one project or one requirement and takes its access from that parent.
    """

    @staticmethod
    def _is_closed(parent: Any) -> bool:
        return getattr(parent.status, "higher_order_status", None) == ObjectHigherOrderStatus.CLOSED

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = SprintCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        project = serializer.validated_data.get("project")
        requirement = serializer.validated_data.get("requirement")
        parent_destination, parent = ("project", project) if project is not None else ("requirement", requirement)

        # The user needs edit on the parent, the same as the parent's own sprint action
        level, _ = get_object_permission(request.user, parent_destination, parent.pk)
        if level is None or level < 2:
            return "No access to the parent object", status.HTTP_403_FORBIDDEN
        if self._is_closed(parent):
            return "The parent object is closed", status.HTTP_400_BAD_REQUEST

        if Sprint.objects.filter(
            is_deleted=False, title=serializer.validated_data["title"], **{parent_destination: parent}
        ).exists():
            return "No duplicated sprints please", status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            created = serializer.save(change_user=request.user, creation_user=request.user)
            AuditService.record_create(request, self.destination, created)

        return SprintSerializer(created).data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        sprint = Sprint.objects.filter(is_deleted=False, pk=self.location_id)
        if not sprint.exists():
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND
        if sprint.first().status == SprintStatus.FINISHED:
            return "A finished sprint can not be deleted", status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            sprint.update(is_deleted=True, change_user=request.user, date_modified=timezone.now())
            AuditService.record_delete(request, self.destination, self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself, so this returns the queryset rather than a ServiceResponse
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[Sprint]:
        sprints = Sprint.objects.filter(is_deleted=False).select_related("project", "requirement")

        if not request.user.is_superuser:
            # Read access on the parent: one of the user's groups holds it AND that group's permission set allows it
            project_groups = UserGroup.objects.filter(
                is_deleted=False, username=request.user, permission_set__is_deleted=False, permission_set__project__gte=1
            ).values("group_id")
            requirement_groups = UserGroup.objects.filter(
                is_deleted=False,
                username=request.user,
                permission_set__is_deleted=False,
                permission_set__requirement__gte=1,
            ).values("group_id")
            project_access = ObjectAssignment.objects.filter(
                is_deleted=False, group_id__in=project_groups, project_id=OuterRef("project_id")
            )
            requirement_access = ObjectAssignment.objects.filter(
                is_deleted=False, group_id__in=requirement_groups, requirement_id=OuterRef("requirement_id")
            )
            sprints = sprints.filter(Exists(project_access) | Exists(requirement_access))

        search = request.query_params.get("search")
        if search:
            sprints = sprints.filter(Q(title__icontains=search) | Q(pk=int(search) if search.isdigit() else None))

        # Finished sprints stay out of the way unless asked for
        if request.query_params.get("include_closed") != "true":
            sprints = sprints.exclude(status=SprintStatus.FINISHED)

        return sprints.annotate(
            calculated_total=_points(False),
            calculated_completed=_points(True),
        ).order_by("-start_date", "-id")

    def retrieve(self, request: AuthenticatedRequest) -> ServiceResponse:
        sprint = Sprint.objects.filter(is_deleted=False, pk=self.location_id).first()
        if sprint is None:
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND

        sprint = SprintMemberService.recalculate_points(sprint)
        sprint.members = SprintMemberService.members(sprint.pk)  # type: ignore[attr-defined]

        return SprintDetailSerializer(sprint, context={"request": request, "method": "GET"}).data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        if not Sprint.objects.filter(
                is_deleted=False,
                pk=self.location_id
        ).exists():
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND

        with (transaction.atomic()):
            # Lock first, then snapshot, so the audit records the state actually replaced
            sprint = Sprint.objects.select_for_update(
            ).get(
                pk=self.location_id
            )

            serializer = SprintSerializer(
                sprint,
                data=request.data,
                context={
                    "request": request,
                    "method": "PATCH"
                },
                partial=True
            )

            if not serializer.is_valid():
                return serializer.errors, status.HTTP_400_BAD_REQUEST

            before = AuditService.snapshot(sprint)
            serializer.save(change_user=request.user)
            AuditService.record_update(request, self.destination, before, sprint, status_is_a_name=True)

        return serializer.data, status.HTTP_200_OK

    def transition(self, request: AuthenticatedRequest, required: str, new_status: str) -> ServiceResponse:
        """Draft -> Current (start) and Current -> Finished (finish)"""
        with transaction.atomic():
            sprint = Sprint.objects.select_for_update().filter(is_deleted=False, pk=self.location_id).first()
            if sprint is None:
                return "Sprint does not exist", status.HTTP_404_NOT_FOUND
            if sprint.status != required:
                return f"Sprint must be {required} to do this", status.HTTP_400_BAD_REQUEST

            before = AuditService.snapshot(sprint)
            sprint.status = new_status
            sprint.change_user = request.user
            sprint.save()
            SprintMemberService.recalculate_points(sprint)
            AuditService.record_update(request, self.destination, before, sprint, status_is_a_name=True)

        return SprintSerializer(sprint).data, status.HTTP_200_OK
