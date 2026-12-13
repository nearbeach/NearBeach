"""Swagger/OpenAPI documentation for ScheduledObjectViewSet, applied with `@apply_schema(SCHEDULED_OBJECT_SCHEMA)`."""
from drf_spectacular.utils import OpenApiResponse, extend_schema

from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.scheduled_object_serializer import (
    ScheduledObjectListSerializer,
    ScheduledObjectSerializer,
)

TAGS = ["Scheduled Objects"]

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or a message such as 'No Access to groups provided'"),
    403: OpenApiResponse(description="Not logged in, or no permission for this scheduled object"),
    404: OpenApiResponse(description="Scheduled object not found"),
}


def _responses(success, *errors):
    errors = errors or (400, 403, 404)
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _doc(summary, description=None, **kwargs):
    return extend_schema(tags=TAGS, summary=summary, description=description, **kwargs)


SCHEDULED_OBJECT_SCHEMA = {
    "list": _doc(
        "List scheduled objects",
        "Paginated list of scheduled objects shared with a group the user is in. Filter with `?search=`.",
        responses={**_responses({200: ScheduledObjectListSerializer(many=True)}, 403), 404: _ERRORS[404]},
    ),
    "create": _doc(
        "Create a scheduled object",
        "Requires permission level 3 or above on `schedule_object`. `group_list` is required and must only "
        "contain groups the user belongs to; objects created by the schedule are shared with those groups. "
        "`object_type` is `project`, `task` or `kanban_card` (which also needs `kanban_card_setup`). "
        "`frequency_attribute` depends on `frequency`: `{days_of_the_week: [...]}` for Set Day of the Week, "
        "`{day_of_the_week: ...}` for Weekly and Fortnightly, `{days_before: n}` for X Days before End of "
        "the Month, and is ignored otherwise. `number_of_repeats` of -1 means no limit.",
        request=ScheduledObjectSerializer,
        responses=_responses({201: ScheduledObjectSerializer}, 400, 403),
    ),
    "retrieve": _doc("Get a scheduled object", responses=_responses({200: ScheduledObjectSerializer}, 403, 404)),
    "partial_update": _doc(
        "Update a scheduled object",
        "Send only the fields to change. Sending `group_list` replaces the groups. Requires level 2 or above.",
        request=ScheduledObjectSerializer,
        responses=_responses({200: ScheduledObjectSerializer}),
    ),
    "destroy": _doc(
        "Delete a scheduled object",
        "Soft-deletes the scheduled object. Requires full permission (level 4).",
        responses=_responses({204: None}, 403, 404),
    ),
    "audit": _doc(
        "List the audit history of a scheduled object",
        "Paginated, newest first. Requires read permission.",
        responses=_responses({200: AuditLogSerializer(many=True)}, 403, 404),
    ),
}
