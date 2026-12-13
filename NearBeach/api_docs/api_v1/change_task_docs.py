"""Swagger/OpenAPI documentation for ChangeTaskViewSet.

A change task belongs to one request for change and takes every permission from it, so each path starts with
`/request_for_change/{request_for_change_id}/change_task/`.
"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema

from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.change_task_serializer import (
    ChangeTaskBlockSerializer,
    ChangeTaskSerializer,
    ChangeTaskStatusSerializer,
)

TAGS = ["ChangeTasks"]

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or a rule of the run sheet that was broken"),
    403: OpenApiResponse(description="Not logged in, or no permission for the request for change"),
    404: OpenApiResponse(description="Request for change or change task not found"),
}


def _path_id(name, description):
    return OpenApiParameter(name=name, type=OpenApiTypes.INT, location=OpenApiParameter.PATH, description=description)


_RFC_ID = _path_id("request_for_change_id", "ID of the request for change the change task belongs to")


def _responses(success, *errors):
    errors = errors or (400, 403, 404)
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _doc(summary, description=None, **kwargs):
    parameters = [_RFC_ID, *kwargs.pop("parameters", [])]
    return extend_schema(tags=TAGS, summary=summary, description=description, parameters=parameters, **kwargs)


CHANGE_TASK_SCHEMA = {
    "list": _doc(
        "List the change tasks of a request_for_change",
        "The whole run sheet (not paginated) ordered by start date. Requires read permission on the request for change.",
        responses=_responses({200: ChangeTaskSerializer(many=True)}, 403, 404),
    ),
    "create": _doc(
        "Add a change task to a request_for_change",
        "Only while the request for change is a Draft. `assigned_user` and `qa_user` are user ids of people in the "
        "groups of the request for change. `seconds` is worked out from the dates, and the request for change's own "
        "dates follow the first start and last end of its change tasks. Requires edit permission (level 2).",
        request=ChangeTaskSerializer,
        responses=_responses({201: ChangeTaskSerializer}),
    ),
    "retrieve": _doc(
        "Get a change task",
        responses=_responses({200: ChangeTaskSerializer}, 403, 404),
    ),
    "partial_update": _doc(
        "Update a change task",
        "Only while the request for change is a Draft. `status` is read only - see the status endpoint. "
        "Requires edit permission (level 2).",
        request=ChangeTaskSerializer,
        responses=_responses({200: ChangeTaskSerializer}),
    ),
    "destroy": _doc(
        "Delete a change task",
        "Soft-deletes the change task and its blocks, only while the request for change is a Draft. "
        "Requires full permission (level 4).",
        responses=_responses({204: None}, 400, 403, 404),
    ),
    "audit": _doc(
        "List the audit history of a change task",
        "Paginated, newest first. Requires read permission on the request for change.",
        responses=_responses({200: AuditLogSerializer(many=True)}, 403, 404),
    ),
    "change_status": _doc(
        "Move a change task through the run",
        "Only while the request for change is Started (423 otherwise). Allowed: Approved/Paused/Ready for QA -> "
        "Started, Started -> Paused / Ready for QA / Finished / Failed, Ready for QA -> Finished / Failed, "
        "Paused -> Failed. A change task that is still blocked can not be started. Requires edit permission (level 2).",
        request=ChangeTaskStatusSerializer,
        responses={
            **_responses({200: ChangeTaskSerializer}),
            423: OpenApiResponse(description="The request for change is not Started"),
        },
    ),
    "block": _doc(
        "Make another change task block this one",
        "`blocked_by` is the id of a change task of the same request for change. It can not be this change task, "
        "already block it, or wait on it (no loops). Only while the request for change is a Draft.",
        request=ChangeTaskBlockSerializer,
        responses=_responses({201: ChangeTaskSerializer}),
    ),
    "block_delete": _doc(
        "Stop another change task blocking this one",
        parameters=[_path_id("blocker_pk", "ID of the blocking change task")],
        responses=_responses({204: None}),
    ),
}
