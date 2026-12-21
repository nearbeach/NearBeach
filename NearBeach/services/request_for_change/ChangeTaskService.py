from typing import Any, Dict, List, Optional

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Max, Min, Prefetch, QuerySet
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import status

from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.request_for_change.change_task import ChangeTask, ChangeTaskBlock
from NearBeach.models.request_for_change.request_for_change import RequestForChange
from NearBeach.models.user import Group, UserGroup
from NearBeach.serializers.change_task_serializer import (
    DONE_STATUSES,
    ChangeTaskBlockSerializer,
    ChangeTaskSerializer,
    ChangeTaskStatusSerializer,
)
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.request_for_change.RequestForChangeService import STATUS_TRANSITIONS
from NearBeach.utils.enums.request_for_change_enums import RequestForChangeStatus

DESTINATION = "change_task"

# Moves a single change task can make once the request for change is running
CHANGE_TASK_TRANSITIONS = {
    from_status: to_statuses
    for from_status, to_statuses in STATUS_TRANSITIONS.items()
    if from_status
    in (
        RequestForChangeStatus.APPROVED,
        RequestForChangeStatus.STARTED,
        RequestForChangeStatus.PAUSED,
        RequestForChangeStatus.READY_FOR_QA,
    )
}


class ChangeTaskService(ObjectServiceAbstraction):
    """Create, read, update, delete and move the change tasks of one request for change

    The service is built with destination="request_for_change", the id of the request for change as the
    parent id and the change task's own id as the location id (0 when there is no single change task).
    """

    # ------------------------------------------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------------------------------------------
    def _rfc(self) -> Optional[RequestForChange]:
        return RequestForChange.objects.filter(pk=self.parent_id, is_deleted=False).first()

    def _queryset(self) -> QuerySet[ChangeTask]:
        """Live change tasks of this request for change, with what the serializer reads already fetched"""
        return (
            ChangeTask.objects.filter(request_for_change_id=self.parent_id, is_deleted=False)
            .select_related("assigned_user", "qa_user")
            .prefetch_related(
                Prefetch(
                    "blocked_change_task",
                    queryset=ChangeTaskBlock.objects.filter(is_deleted=False).select_related("change_task_blocks"),
                )
            )
        )

    def _get(self, pk: Any) -> Optional[ChangeTask]:
        return self._queryset().filter(pk=pk).first()

    def _users_in_groups(self) -> QuerySet[User]:
        """Everyone who may be given a change task - the members of the groups of the request for change"""
        return User.objects.filter(
            is_active=True,
            pk__in=UserGroup.objects.filter(
                is_deleted=False,
                group_id__in=ObjectAssignment.objects.filter(
                    is_deleted=False,
                    request_for_change_id=self.parent_id,
                    group_id__isnull=False,
                ).values("group_id"),
            ).values("username_id"),
        )

    def _check_users(self, validated: Dict[str, Any]) -> Optional[Dict[str, List[str]]]:
        errors: Dict[str, List[str]] = {}
        allowed = self._users_in_groups()
        for field in ("assigned_user", "qa_user"):
            user = validated.get(field)
            if user is not None and not allowed.filter(pk=user.pk).exists():
                errors[field] = [str(_("The user must belong to one of the groups of the request for change"))]
        return errors or None

    @staticmethod
    def _locked(rfc: RequestForChange) -> Optional[ServiceResponse]:
        """The run sheet is frozen once the request for change has left Draft"""
        if rfc.status != RequestForChangeStatus.DRAFT:
            return (
                {"status": [str(_("The change tasks of a request for change can only be changed while it is a draft"))]},
                status.HTTP_400_BAD_REQUEST,
            )
        return None

    @staticmethod
    def _recalculate_rfc_dates(request: AuthenticatedRequest, rfc: RequestForChange) -> None:
        """The request for change runs from the first change task start to the last change task end

        The gap between the old end and the release date is kept, so the release date follows the end date.
        Call inside the same transaction as the change task write.
        """
        tasks = ChangeTask.objects.filter(request_for_change=rfc, is_deleted=False)
        if not tasks.exists():
            return

        bounds = tasks.aggregate(start=Min("start_date"), end=Max("end_date"))
        delta = (
            abs(rfc.implementation_release_date - rfc.implementation_end_date)
            if rfc.implementation_release_date is not None and rfc.implementation_end_date is not None
            else None
        )

        before = AuditService.snapshot(rfc)
        rfc.implementation_start_date = bounds["start"]
        rfc.implementation_end_date = bounds["end"]
        rfc.implementation_release_date = bounds["end"] + delta if delta is not None else bounds["end"]
        rfc.change_user = request.user
        rfc.save()
        AuditService.record_update(request, "request_for_change", before, rfc)

    # ------------------------------------------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------------------------------------------
    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Every change task of the request for change, in run sheet order"""
        tasks = self._queryset().order_by("start_date", "end_date", "id")
        return ChangeTaskSerializer(tasks, many=True).data, status.HTTP_200_OK

    def retrieve(self, request: AuthenticatedRequest) -> ServiceResponse:
        task = self._get(self.location_id)
        if task is None:
            return "Change task does not exist", status.HTTP_404_NOT_FOUND

        # The groups of the request for change - the frontend works out what the user may do from them
        task.parent_group_list = Group.objects.filter(  # type: ignore[attr-defined]
            is_deleted=False,
            id__in=ObjectAssignment.objects.filter(
                is_deleted=False,
                request_for_change_id=self.parent_id,
                group_id__isnull=False,
            ).values("group_id"),
        )

        return ChangeTaskSerializer(task).data, status.HTTP_200_OK

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        rfc = self._rfc()
        if rfc is None:
            return "Request for change does not exist", status.HTTP_404_NOT_FOUND
        locked = self._locked(rfc)
        if locked is not None:
            return locked

        serializer = ChangeTaskSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        errors = self._check_users(serializer.validated_data)
        if errors is not None:
            return errors, status.HTTP_400_BAD_REQUEST

        start = serializer.validated_data["start_date"]
        end = serializer.validated_data["end_date"]

        with transaction.atomic():
            rfc = RequestForChange.objects.select_for_update().get(pk=self.parent_id)
            task = serializer.save(
                request_for_change=rfc,
                seconds=int((end - start).total_seconds()),
                status=RequestForChangeStatus.DRAFT,
                change_user=request.user,
                creation_user=request.user,
            )
            AuditService.record_create(request, DESTINATION, task)
            self._recalculate_rfc_dates(request, rfc)

        return ChangeTaskSerializer(self._get(task.pk)).data, status.HTTP_201_CREATED

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        task = self._get(self.location_id)
        rfc = self._rfc()
        if task is None or rfc is None:
            return "Change task does not exist", status.HTTP_404_NOT_FOUND
        locked = self._locked(rfc)
        if locked is not None:
            return locked

        serializer = ChangeTaskSerializer(task, data=request.data, partial=True)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        errors = self._check_users(serializer.validated_data)
        if errors is not None:
            return errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            rfc = RequestForChange.objects.select_for_update().get(pk=self.parent_id)
            task = ChangeTask.objects.select_for_update().get(pk=self.location_id)
            serializer.instance = task
            before = AuditService.snapshot(task)
            start = serializer.validated_data.get("start_date", task.start_date)
            end = serializer.validated_data.get("end_date", task.end_date)
            serializer.save(seconds=int((end - start).total_seconds()), change_user=request.user)
            AuditService.record_update(request, DESTINATION, before, task)
            self._recalculate_rfc_dates(request, rfc)

        return ChangeTaskSerializer(self._get(self.location_id)).data, status.HTTP_200_OK

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        task = self._get(self.location_id)
        rfc = self._rfc()
        if task is None or rfc is None:
            return "Change task does not exist", status.HTTP_404_NOT_FOUND
        locked = self._locked(rfc)
        if locked is not None:
            return locked

        with transaction.atomic():
            rfc = RequestForChange.objects.select_for_update().get(pk=self.parent_id)
            now = timezone.now()
            ChangeTask.objects.filter(pk=self.location_id).update(is_deleted=True, change_user=request.user, date_modified=now)
            # A deleted change task neither blocks nor is blocked
            for field in ("change_task_blocks", "blocked_change_task"):
                ChangeTaskBlock.objects.filter(is_deleted=False, **{field: self.location_id}).update(
                    is_deleted=True, change_user=request.user, date_modified=now
                )
            AuditService.record_delete(request, DESTINATION, self.location_id)
            self._recalculate_rfc_dates(request, rfc)

        return {}, status.HTTP_204_NO_CONTENT

    # ------------------------------------------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------------------------------------------
    def change_status(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Work a change task through the run: start, pause, ready for QA, finish or fail"""
        task = self._get(self.location_id)
        rfc = self._rfc()
        if task is None or rfc is None:
            return "Change task does not exist", status.HTTP_404_NOT_FOUND

        serializer = ChangeTaskStatusSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        new_status = int(serializer.validated_data["status"])

        # Tasks only move while the request for change is running
        if rfc.status != RequestForChangeStatus.STARTED:
            return (
                {"status": [str(_("The request for change has to be started before its change tasks can move"))]},
                status.HTTP_423_LOCKED,
            )

        if new_status not in CHANGE_TASK_TRANSITIONS.get(task.status, ()):
            return (
                {
                    "status": [
                        str(_("A change task can not move from %(old)s to %(new)s"))
                        % {
                            "old": RequestForChangeStatus(task.status).label,
                            "new": RequestForChangeStatus(new_status).label,
                        }
                    ]
                },
                status.HTTP_400_BAD_REQUEST,
            )

        if new_status == RequestForChangeStatus.STARTED and ChangeTaskSerializer(task).data["is_blocked"]:
            return (
                {"status": [str(_("The change task is blocked by a change task that has not finished"))]},
                status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            task = ChangeTask.objects.select_for_update().get(pk=self.location_id)
            before = AuditService.snapshot(task)
            task.status = new_status
            task.change_user = request.user
            task.save()
            AuditService.record_update(request, DESTINATION, before, task)

        return ChangeTaskSerializer(self._get(self.location_id)).data, status.HTTP_200_OK

    # ------------------------------------------------------------------------------------------------------
    # Blocks
    # ------------------------------------------------------------------------------------------------------
    def _blocks_transitively(self, start_pk: int, target_pk: int) -> bool:
        """True when `start_pk` (directly or through others) already waits on `target_pk`"""
        seen = set()
        stack = [start_pk]
        while stack:
            current = stack.pop()
            if current == target_pk:
                return True
            if current in seen:
                continue
            seen.add(current)
            stack.extend(
                ChangeTaskBlock.objects.filter(is_deleted=False, blocked_change_task=current).values_list(
                    "change_task_blocks_id", flat=True
                )
            )
        return False

    def add_block(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Make another change task of the same request for change block this one"""
        task = self._get(self.location_id)
        rfc = self._rfc()
        if task is None or rfc is None:
            return "Change task does not exist", status.HTTP_404_NOT_FOUND
        locked = self._locked(rfc)
        if locked is not None:
            return locked

        serializer = ChangeTaskBlockSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        blocker = self._get(serializer.validated_data["blocked_by"])
        if blocker is None:
            return {"blocked_by": [str(_("Change task does not exist in this request for change"))]}, status.HTTP_400_BAD_REQUEST
        if blocker.pk == task.pk:
            return {"blocked_by": [str(_("A change task can not block itself"))]}, status.HTTP_400_BAD_REQUEST
        if ChangeTaskBlock.objects.filter(
            is_deleted=False, change_task_blocks=blocker, blocked_change_task=task
        ).exists():
            return {"blocked_by": [str(_("The change task is already blocked by it"))]}, status.HTTP_400_BAD_REQUEST
        # The blocker must not already wait on this task - that would make them wait on each other forever
        if self._blocks_transitively(blocker.pk, task.pk):
            return {"blocked_by": [str(_("That would make the change tasks wait on each other"))]}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            ChangeTaskBlock.objects.create(
                change_task_blocks=blocker,
                blocked_change_task=task,
                change_user=request.user,
                creation_user=request.user,
            )
            AuditService.record(
                request,
                DESTINATION,
                task.pk,
                "update",
                {"blocked_by": {"old": None, "new": blocker.title}},
                str(_("Blocked by another change task")),
            )

        return ChangeTaskSerializer(self._get(self.location_id)).data, status.HTTP_201_CREATED

    def remove_block(self, request: AuthenticatedRequest, blocker_pk: Any) -> ServiceResponse:
        task = self._get(self.location_id)
        rfc = self._rfc()
        if task is None or rfc is None:
            return "Change task does not exist", status.HTTP_404_NOT_FOUND
        locked = self._locked(rfc)
        if locked is not None:
            return locked

        with transaction.atomic():
            block = ChangeTaskBlock.objects.filter(
                is_deleted=False, change_task_blocks_id=blocker_pk, blocked_change_task=task
            ).select_related("change_task_blocks").first()
            if block is None:
                return "The change task is not blocked by that change task", status.HTTP_404_NOT_FOUND

            ChangeTaskBlock.objects.filter(pk=block.pk).update(
                is_deleted=True, change_user=request.user, date_modified=timezone.now()
            )
            AuditService.record(
                request,
                DESTINATION,
                task.pk,
                "update",
                {"blocked_by": {"old": block.change_task_blocks.title, "new": None}},
                str(_("No longer blocked by another change task")),
            )

        return {}, status.HTTP_204_NO_CONTENT
