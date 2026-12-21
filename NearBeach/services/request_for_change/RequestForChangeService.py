from typing import Any, Dict, List, Optional, Tuple

from django.utils.translation import gettext_lazy as _
from rest_framework import status

from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.utils.enums.audit_enums import AuditAction
from NearBeach.utils.enums.request_for_change_enums import RequestForChangeApproval, RequestForChangeStatus

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Exists, OuterRef, QuerySet, Q, F
from django.utils import timezone

from NearBeach.models.request_for_change.request_for_change import RequestForChange, RequestForChangeGroupApproval
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.user import UserGroup, Group
from NearBeach.serializers.request_for_change_serializer import (
    RequestForChangeGroupApprovalSerializer,
    RequestForChangeSerializer,
    RequestForChangeStatusSerializer,
)
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.utils.api.check_group_list import check_group_list


# Fields that must be filled out before a request for change can be submitted for approval
SUBMIT_REQUIRED_FIELDS: Tuple[str, ...] = (
    "description",
    "type",
    "lead",
    "implementation_start_date",
    "implementation_end_date",
    "implementation_release_date",
    "risk_and_impact_analysis",
    "implementation_plan",
    "backout_plan",
    "test_plan",
)

# Fields that can still be changed once the request for change has left Draft
ALWAYS_EDITABLE_FIELDS = {"lead", "meta_data"}

# Moves the "status" action allows. Submit, approve and reject have their own actions as they involve the groups
STATUS_TRANSITIONS: Dict[Any, Tuple[Any, ...]] = {
    RequestForChangeStatus.WAITING_FOR_APPROVAL: (RequestForChangeStatus.DRAFT,),
    RequestForChangeStatus.REJECTED: (RequestForChangeStatus.DRAFT,),
    RequestForChangeStatus.APPROVED: (RequestForChangeStatus.STARTED,),
    RequestForChangeStatus.STARTED: (
        RequestForChangeStatus.PAUSED,
        RequestForChangeStatus.READY_FOR_QA,
        RequestForChangeStatus.FINISHED,
        RequestForChangeStatus.FAILED,
    ),
    RequestForChangeStatus.PAUSED: (RequestForChangeStatus.STARTED, RequestForChangeStatus.FAILED),
    RequestForChangeStatus.READY_FOR_QA: (
        RequestForChangeStatus.STARTED,
        RequestForChangeStatus.FINISHED,
        RequestForChangeStatus.FAILED,
    ),
}


class RequestForChangeService(ObjectServiceAbstraction):
    """Service to help create, read, update, and delete request_for_change objects"""

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Method for creating a new request_for_change"""
        serializer = RequestForChangeSerializer(
            context={
                "request": request,
                "method": "POST",
            },
            data=request.data,
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Check that there are groups
        group_list = serializer.validated_data.get("group_list", [])
        if not check_group_list(request.user, group_list):
            return "No Access to groups provided", status.HTTP_400_BAD_REQUEST

        # Create the request_for_change - and its audit entry in the same transaction
        with transaction.atomic():
            created_request_for_change = serializer.save(
                change_user=request.user, creation_user=request.user
            )
            AuditService.record_create(request, self.destination, created_request_for_change)

        # Re-serialize the created request_for_change so it is in the same shape for the user
        serializer = RequestForChangeSerializer(created_request_for_change, many=False)

        return serializer.data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        request_for_change = RequestForChange.objects.filter(
            pk=int(self.location_id),
            is_deleted=False,
        )

        if len(request_for_change) == 0:
            return "Request for change was not found", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            request_for_change.update(
                is_deleted=True,
                change_user=request.user,
                date_modified=timezone.now(),
            )
            AuditService.record_delete(request, self.destination, self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself, so this returns the queryset rather than a ServiceResponse
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[RequestForChange]:
        # Correlated EXISTS rather than id__in - on MySQL the IN form walks every request_for_change the user can see
        # before filtering, where EXISTS lets the database walk request_for_changes and check each one
        object_assignment_results = ObjectAssignment.objects.filter(
            request_for_change_id=OuterRef("pk"),
            is_deleted=False,
            group_id__in=UserGroup.objects.filter(
                is_deleted=False,
                username=request.user,
            ).values(
                "group_id",
            ),
        )

        # The lead is nested in every row - fetch it in the same query
        request_for_change_results = RequestForChange.objects.filter(
            Exists(object_assignment_results),
            is_deleted=False,
        ).select_related("lead")

        # Filter by search parameter in the query string
        search = request.query_params.get("search", None)
        if search is not None:
            # Translate search to id
            search_id = int(search) if str.isdigit(search) else None

            # Apply search filter
            request_for_change_results = request_for_change_results.filter(
                Q(title__icontains=search) | Q(id=search_id)
            )

        show_closed = request.query_params.get("show_closed", None)
        if not show_closed == "true":
            # Hide all the closed
            request_for_change_results = request_for_change_results.exclude(
                status__in=(
                    RequestForChangeStatus.FAILED,
                    RequestForChangeStatus.FINISHED,
                    RequestForChangeStatus.REJECTED,
                )
            )

        return request_for_change_results

    def retrieve(self, request: AuthenticatedRequest) -> ServiceResponse:
        request_for_change_results = RequestForChange.objects.filter(
            is_deleted=False,
            pk=int(self.location_id),
        ).first()
        if request_for_change_results is None:
            return "RequestForChange does not exist", status.HTTP_404_NOT_FOUND

        # Get assigned object
        object_assignments = ObjectAssignment.objects.filter(
            is_deleted=False,
            request_for_change_id=int(self.location_id),
        )

        # Define groups list
        # group_list and user_list are extra attributes the serializer reads
        request_for_change_results.group_list = Group.objects.filter(
            is_deleted=False,
            id__in=object_assignments.filter(
                group_id__isnull=False,
            ).values("group_id"),
        )

        # Define user list
        request_for_change_results.user_list = User.objects.filter(
            pk__in=object_assignments.filter(
                assigned_user__isnull=False,
            ).values("assigned_user_id"),
        ).annotate(profile_picture=F("userprofilepicture__document_id__key"))

        # Append extra data

        # Create the serializer
        serializer = RequestForChangeSerializer(
            request_for_change_results,
            context={
                "request": request,
                "method": "GET",
            },
        )

        return serializer.data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        # Get request_for_change
        request_for_change = RequestForChange.objects.get(pk=int(self.location_id))

        # Once submitted, the content is frozen - only the lead (and meta data) can change
        if request_for_change.status != RequestForChangeStatus.DRAFT:
            frozen = set(dict(request.data).keys()) - ALWAYS_EDITABLE_FIELDS
            if frozen:
                return (
                    {"status": [str(_("Only a draft request for change can be edited"))]},
                    status.HTTP_400_BAD_REQUEST,
                )

        # Setup serializer
        serializer = RequestForChangeSerializer(
            request_for_change,
            data=request.data,
            context={
                "request": request,
                "method": "PATCH",
            },
            partial=True,
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # The lead has to be someone who can work on this request for change
        lead = serializer.validated_data.get("lead", None)
        if lead is not None and not self._user_in_groups(lead):
            return (
                {"lead": [str(_("The lead must belong to one of the groups of this request for change"))]},
                status.HTTP_400_BAD_REQUEST,
            )

        # Make sure we update the change user, and log what changed in the same transaction
        with transaction.atomic():
            # Lock the row first, then snapshot, so the audit records the state actually replaced
            # (select_for_update is a no-op on SQLite)
            request_for_change = RequestForChange.objects.select_for_update().get(pk=int(self.location_id))
            serializer.instance = request_for_change
            before = AuditService.snapshot(request_for_change)
            serializer.save(change_user=request.user)
            AuditService.record_update(request, self.destination, before, request_for_change)

        return serializer.data, status.HTTP_200_OK

    # ------------------------------------------------------------------------------------------------------
    # Approval workflow
    # ------------------------------------------------------------------------------------------------------
    def _user_in_groups(self, user: User) -> bool:
        """True when the user is an active member of any group assigned to this request for change"""
        return bool(
            user.is_active
            and UserGroup.objects.filter(
                is_deleted=False,
                username=user,
                group_id__in=self._group_ids(),
            ).exists()
        )

    def _group_ids(self) -> QuerySet[ObjectAssignment, int]:
        return ObjectAssignment.objects.filter(
            is_deleted=False,
            request_for_change_id=int(self.location_id),
            group_id__isnull=False,
        ).values_list("group_id", flat=True)

    def _get_live(self) -> Optional[RequestForChange]:
        return RequestForChange.objects.filter(pk=int(self.location_id), is_deleted=False).first()

    def _set_status(
        self,
        request: AuthenticatedRequest,
        request_for_change: RequestForChange,
        new_status: Any,
        change_task_status: Optional[Any] = None,
    ) -> None:
        """Move the status, cascade to the change tasks and write the audit row (call inside a transaction)"""
        before = AuditService.snapshot(request_for_change)
        request_for_change.status = new_status
        request_for_change.change_user = request.user
        request_for_change.save()
        AuditService.record_update(request, self.destination, before, request_for_change)

        if change_task_status is not None:
            ChangeTask.objects.filter(
                is_deleted=False,
                request_for_change_id=request_for_change.pk,
            ).update(status=change_task_status, change_user=request.user, date_modified=timezone.now())

    def _record_approval(
        self,
        request: AuthenticatedRequest,
        approval: RequestForChangeGroupApproval,
        old: Any,
        new: Any,
        summary: str,
    ) -> None:
        AuditService.record(
            request,
            self.destination,
            self.location_id,
            str(AuditAction.UPDATE),
            {
                f"approval_{approval.group_id}": {
                    "old": RequestForChangeApproval(old).label,
                    "new": RequestForChangeApproval(new).label,
                }
            },
            summary,
        )

    def _check_all_approved(
        self, request: AuthenticatedRequest, request_for_change: RequestForChange
    ) -> None:
        """When no group is still waiting, the request for change is approved (and so are its change tasks)"""
        still_waiting = RequestForChangeGroupApproval.objects.filter(
            is_deleted=False,
            request_for_change=request_for_change,
            approval=RequestForChangeApproval.WAITING,
        ).exists()
        if not still_waiting:
            self._set_status(
                request,
                request_for_change,
                RequestForChangeStatus.APPROVED,
                RequestForChangeStatus.APPROVED,
            )

    def submit(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Draft -> Waiting for approval. Every field needed for the approvers has to be filled out"""
        request_for_change = self._get_live()
        if request_for_change is None:
            return "Request for change was not found", status.HTTP_404_NOT_FOUND

        if request_for_change.status != RequestForChangeStatus.DRAFT:
            return {"status": [str(_("Only a draft request for change can be submitted"))]}, status.HTTP_400_BAD_REQUEST

        missing: Dict[str, List[str]] = {
            field: [str(_("This field has to be filled out before the request for change can be submitted"))]
            for field in SUBMIT_REQUIRED_FIELDS
            if getattr(request_for_change, field) in (None, "")
        }
        if missing:
            return missing, status.HTTP_400_BAD_REQUEST

        groups = Group.objects.filter(is_deleted=False, id__in=self._group_ids())

        with transaction.atomic():
            request_for_change = RequestForChange.objects.select_for_update().get(pk=int(self.location_id))

            # Fresh round of approvals - a group without a group leader approves itself
            RequestForChangeGroupApproval.objects.filter(
                is_deleted=False,
                request_for_change=request_for_change,
            ).update(is_deleted=True, change_user=request.user, date_modified=timezone.now())

            self._set_status(
                request,
                request_for_change,
                RequestForChangeStatus.WAITING_FOR_APPROVAL,
                RequestForChangeStatus.WAITING_FOR_APPROVAL,
            )

            for group in groups:
                has_leader = UserGroup.objects.filter(
                    is_deleted=False,
                    group=group,
                    group_leader=True,
                ).exists()
                RequestForChangeGroupApproval.objects.create(
                    request_for_change=request_for_change,
                    group=group,
                    approval=(
                        RequestForChangeApproval.WAITING if has_leader else RequestForChangeApproval.APPROVED
                    ),
                    change_user=request.user,
                    creation_user=request.user,
                )

            self._check_all_approved(request, request_for_change)

        return self._status_payload(request_for_change), status.HTTP_200_OK

    def _leader_waiting_approvals(
        self, request: AuthenticatedRequest
    ) -> QuerySet[RequestForChangeGroupApproval]:
        return RequestForChangeGroupApproval.objects.filter(
            is_deleted=False,
            request_for_change_id=int(self.location_id),
            approval=RequestForChangeApproval.WAITING,
            group_id__in=UserGroup.objects.filter(
                is_deleted=False,
                username=request.user,
                group_leader=True,
            ).values("group_id"),
        )

    def approve(self, request: AuthenticatedRequest) -> ServiceResponse:
        """A group leader approves for every group they lead on this request for change"""
        request_for_change = self._get_live()
        if request_for_change is None:
            return "Request for change was not found", status.HTTP_404_NOT_FOUND

        if request_for_change.status != RequestForChangeStatus.WAITING_FOR_APPROVAL:
            return {"status": [str(_("The request for change is not waiting for approval"))]}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            request_for_change = RequestForChange.objects.select_for_update().get(pk=int(self.location_id))
            approvals = list(self._leader_waiting_approvals(request))
            if not approvals:
                return (
                    "You are not a group leader with an approval waiting",
                    status.HTTP_403_FORBIDDEN,
                )

            for approval in approvals:
                approval.approval = RequestForChangeApproval.APPROVED  # type: ignore[assignment]  # stubs read the label tuple
                approval.change_user = request.user
                approval.save()
                self._record_approval(
                    request, approval, RequestForChangeApproval.WAITING, RequestForChangeApproval.APPROVED,
                    str(_("Approved by a group leader")),
                )

            self._check_all_approved(request, request_for_change)

        return self._status_payload(request_for_change), status.HTTP_200_OK

    def reject(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Any group leader waiting to approve can reject - this rejects the whole request for change"""
        request_for_change = self._get_live()
        if request_for_change is None:
            return "Request for change was not found", status.HTTP_404_NOT_FOUND

        if request_for_change.status != RequestForChangeStatus.WAITING_FOR_APPROVAL:
            return {"status": [str(_("The request for change is not waiting for approval"))]}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            request_for_change = RequestForChange.objects.select_for_update().get(pk=int(self.location_id))
            if not self._leader_waiting_approvals(request).exists():
                return (
                    "You are not a group leader with an approval waiting",
                    status.HTTP_403_FORBIDDEN,
                )

            for approval in RequestForChangeGroupApproval.objects.filter(
                is_deleted=False,
                request_for_change=request_for_change,
            ).exclude(approval=RequestForChangeApproval.REJECTED):
                old = approval.approval
                approval.approval = RequestForChangeApproval.REJECTED
                approval.change_user = request.user
                approval.save()
                self._record_approval(
                    request, approval, old, RequestForChangeApproval.REJECTED, str(_("Rejected by a group leader"))
                )

            self._set_status(
                request,
                request_for_change,
                RequestForChangeStatus.REJECTED,
                RequestForChangeStatus.REJECTED,
            )

        return self._status_payload(request_for_change), status.HTTP_200_OK

    def change_status(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Move on through the rest of the life cycle (start, pause, QA, finish, fail, back to draft)"""
        serializer = RequestForChangeStatusSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        new_status = int(serializer.validated_data["status"])

        request_for_change = self._get_live()
        if request_for_change is None:
            return "Request for change was not found", status.HTTP_404_NOT_FOUND

        if new_status not in STATUS_TRANSITIONS.get(request_for_change.status, ()):
            return (
                {
                    "status": [
                        str(_("A request for change can not move from %(old)s to %(new)s")) % {
                            "old": RequestForChangeStatus(request_for_change.status).label,
                            "new": RequestForChangeStatus(new_status).label,
                        }
                    ]
                },
                status.HTTP_400_BAD_REQUEST,
            )

        # A request for change can only be finished once every change task is finished, rejected or failed
        if new_status == RequestForChangeStatus.FINISHED and ChangeTask.objects.filter(
            is_deleted=False,
            request_for_change_id=int(self.location_id),
        ).exclude(
            status__in=(
                RequestForChangeStatus.FINISHED,
                RequestForChangeStatus.REJECTED,
                RequestForChangeStatus.FAILED,
            )
        ).exists():
            return (
                {"status": [str(_("Every change task has to be finished, rejected or failed first"))]},
                status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            request_for_change = RequestForChange.objects.select_for_update().get(pk=int(self.location_id))
            if new_status == RequestForChangeStatus.DRAFT:
                # Back to draft - the approvals start again on the next submit
                RequestForChangeGroupApproval.objects.filter(
                    is_deleted=False,
                    request_for_change=request_for_change,
                ).update(is_deleted=True, change_user=request.user, date_modified=timezone.now())
                self._set_status(request, request_for_change, new_status, RequestForChangeStatus.DRAFT)
            else:
                self._set_status(request, request_for_change, new_status)

        return self._status_payload(request_for_change), status.HTTP_200_OK

    @staticmethod
    def _status_payload(request_for_change: RequestForChange) -> Dict[str, Dict[str, object]]:
        return {
            "status": {
                "value": request_for_change.status,
                "label": RequestForChangeStatus(request_for_change.status).label,
            }
        }

    def get_approvals(self, request: AuthenticatedRequest) -> ServiceResponse:
        """The approval of every group on the request for change, flagged where the signed in user can act"""
        approvals = list(
            RequestForChangeGroupApproval.objects.filter(
                is_deleted=False,
                request_for_change_id=int(self.location_id),
            ).select_related("group", "group__parent_group").order_by("group__name")
        )

        led_groups = set(
            UserGroup.objects.filter(
                is_deleted=False,
                username=request.user,
                group_leader=True,
            ).values_list("group_id", flat=True)
        )
        for approval in approvals:
            approval.can_approve = (
                approval.approval == RequestForChangeApproval.WAITING and approval.group_id in led_groups
            )

        return RequestForChangeGroupApprovalSerializer(approvals, many=True).data, status.HTTP_200_OK
