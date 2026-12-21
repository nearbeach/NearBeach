from typing import Any, Dict, List, Type

from django.db import models, transaction
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils import timezone
from rest_framework import status

from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.project import Project
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.sprint.sprint import Sprint
from NearBeach.models.sprint.sprint_object_assignment import SprintObjectAssignment
from NearBeach.models.task import Task
from NearBeach.models.user import UserGroup
from NearBeach.serializers.sprint_serializer import SprintMemberCreateSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectId,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.enums.audit_enums import AuditAction
from NearBeach.utils.enums.status_enums import ObjectHigherOrderStatus, SprintStatus

MEMBER_MODELS: Dict[str, Type[models.Model]] = {
    "requirement_item": RequirementItem,
    "project": Project,
    "task": Task,
}


class SprintMemberService(ObjectServiceAbstraction):
    """Service dealing with the requirement items, projects and tasks inside a sprint.

    destination is always "sprint" and parent_id the sprint's id. location_id is the
    sprint_object_assignment being removed (0 otherwise).
    """

    # ---- helpers ------------------------------------------------------------------------------------

    def _sprint(self) -> Sprint | None:
        return Sprint.objects.filter(is_deleted=False, pk=self.parent_id).first()

    @staticmethod
    def visible_objects(request: AuthenticatedRequest, object_type: str) -> QuerySet[Any]:
        """Live objects of this type the user's groups can reach. A requirement item is reached through its
        requirement. Superusers see everything."""
        model = MEMBER_MODELS[object_type]
        results = model.objects.filter(is_deleted=False)  # type: ignore[attr-defined]
        if request.user.is_superuser:
            return results

        user_groups = UserGroup.objects.filter(
            is_deleted=False,
            username=request.user,
        ).values("group_id")
        if object_type == "requirement_item":
            access = ObjectAssignment.objects.filter(
                is_deleted=False, group_id__in=user_groups, requirement_id=OuterRef("requirement_id")
            )
        else:
            access = ObjectAssignment.objects.filter(
                is_deleted=False, group_id__in=user_groups, **{f"{object_type}_id": OuterRef("pk")}
            )
        return results.filter(Exists(access))

    @staticmethod
    def _row(assignment_id: int, object_type: str, obj: Any) -> Dict[str, Any]:
        return {
            "sprint_object_assignment_id": assignment_id,
            "object_type": object_type,
            "object_id": obj.pk,
            "title": obj.title,
            "status_id": obj.status_id,
            "status": obj.status.status,
            "higher_order_status": obj.status.higher_order_status,
            "story_point": obj.story_point,
            "start_date": getattr(obj, "start_date", None),
            "end_date": getattr(obj, "end_date", None),
        }

    @classmethod
    def members(cls, sprint_id: ObjectId) -> List[Dict[str, Any]]:
        """Every live object in the sprint, one query per object type"""
        assignments = SprintObjectAssignment.objects.filter(is_deleted=False, sprint_id=sprint_id)
        rows: List[Dict[str, Any]] = []
        for object_type, model in MEMBER_MODELS.items():
            assigned = {
                getattr(a, f"{object_type}_id"): a.pk
                for a in assignments.filter(**{f"{object_type}__isnull": False})
            }
            if not assigned:
                continue
            objects = model.objects.filter(  # type: ignore[attr-defined]
                is_deleted=False, pk__in=assigned.keys()
            ).select_related("status")
            rows.extend(cls._row(assigned[o.pk], object_type, o) for o in objects)
        return rows

    @classmethod
    def recalculate_points(cls, sprint: Sprint) -> Sprint:
        """The sprint's story points are always derived from its members"""
        members = cls.members(sprint.pk)
        total = sum(m["story_point"] for m in members)
        completed = sum(
            m["story_point"] for m in members if m["higher_order_status"] == ObjectHigherOrderStatus.CLOSED
        )
        if (sprint.total_story_points, sprint.completed_story_points) != (total, completed):
            # update() on purpose: derived data, not a change a person made
            Sprint.objects.filter(pk=sprint.pk).update(total_story_points=total, completed_story_points=completed)
            sprint.total_story_points = total
            sprint.completed_story_points = completed
        return sprint

    # ---- service methods ----------------------------------------------------------------------------

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        if self._sprint() is None:
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND
        return self.members(self.parent_id), status.HTTP_200_OK

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        sprint = self._sprint()
        if sprint is None:
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND
        if sprint.status == SprintStatus.FINISHED:
            return "A finished sprint can not be changed", status.HTTP_400_BAD_REQUEST

        serializer = SprintMemberCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        object_type: str = serializer.validated_data["object_type"]
        object_ids: List[int] = list(dict.fromkeys(serializer.validated_data["object_id"]))

        # Only objects the user can reach, that are not closed
        allowed = self.visible_objects(request, object_type).filter(
            pk__in=object_ids
        ).exclude(status__higher_order_status=ObjectHigherOrderStatus.CLOSED)
        found = {obj.pk: obj for obj in allowed}
        if len(found) != len(object_ids):
            return "Object does not exist, is closed, or you do not have access", status.HTTP_400_BAD_REQUEST

        already_in = set(
            SprintObjectAssignment.objects.filter(
                is_deleted=False, sprint_id=sprint.pk, **{f"{object_type}_id__in": object_ids}
            ).values_list(f"{object_type}_id", flat=True)
        )
        if already_in:
            return "Object is already in the sprint", status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            for object_id in object_ids:
                SprintObjectAssignment.objects.create(
                    sprint_id=sprint,
                    change_user=request.user,
                    creation_user=request.user,
                    **{f"{object_type}_id": object_id},
                )
            self.recalculate_points(sprint)
            AuditService.record(
                request,
                "sprint",
                sprint.pk,
                str(AuditAction.UPDATE),
                {"members": {"old": None, "new": [f"{object_type} {i}" for i in object_ids]}},
                "Added to sprint",
            )

        return self.members(sprint.pk), status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        """location_id is the sprint_object_assignment id"""
        sprint = self._sprint()
        if sprint is None:
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND
        if sprint.status == SprintStatus.FINISHED:
            return "A finished sprint can not be changed", status.HTTP_400_BAD_REQUEST

        assignment = SprintObjectAssignment.objects.filter(
            is_deleted=False, pk=self.location_id, sprint_id=sprint.pk
        )
        if not assignment.exists():
            return "Object does not exist", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            label = next(
                (
                    f"{t} {getattr(a, f'{t}_id')}"
                    for a in assignment
                    for t in MEMBER_MODELS
                    if getattr(a, f"{t}_id") is not None
                ),
                "object",
            )
            assignment.update(is_deleted=True, change_user=request.user, date_modified=timezone.now())
            self.recalculate_points(sprint)
            AuditService.record(
                request,
                "sprint",
                sprint.pk,
                str(AuditAction.UPDATE),
                {"members": {"old": label, "new": None}},
                "Removed from sprint",
            )

        return {}, status.HTTP_204_NO_CONTENT

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Members are added and removed, never edited

    def potential(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Objects that could be added: ?object_type=task&search=text"""
        sprint = self._sprint()
        if sprint is None:
            return "Sprint does not exist", status.HTTP_404_NOT_FOUND

        object_type = request.query_params.get("object_type", "")
        if object_type not in MEMBER_MODELS:
            return "object_type is not allowed", status.HTTP_400_BAD_REQUEST

        results = self.visible_objects(request, object_type).exclude(
            status__higher_order_status=ObjectHigherOrderStatus.CLOSED
        ).exclude(
            pk__in=SprintObjectAssignment.objects.filter(
                is_deleted=False, sprint_id=sprint.pk, **{f"{object_type}__isnull": False}
            ).values(f"{object_type}_id")
        )
        search = request.query_params.get("search")
        if search:
            results = results.filter(Q(title__icontains=search) | Q(pk=int(search) if search.isdigit() else None))

        data = [
            {"object_type": object_type, "object_id": o.pk, "title": o.title, "status": o.status.status}
            for o in results.select_related("status").order_by("-pk")[:20]
        ]
        return data, status.HTTP_200_OK
