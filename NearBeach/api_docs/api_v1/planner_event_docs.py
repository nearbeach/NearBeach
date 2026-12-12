"""Swagger/OpenAPI documentation for PlannerEventViewSet.

Applied with `@apply_schema(PLANNER_EVENT_SCHEMA)` - keys are the view's method names.
"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema

from NearBeach.serializers.planner_event_serializer import PlannerEventSerializer

TAGS = ["Planner"]

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or a message such as 'start and end are required'"),
    403: OpenApiResponse(description="Not logged in"),
    404: OpenApiResponse(description="Planner event not found (or it belongs to another user)"),
}


def _responses(success, *errors):
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _doc(summary, description=None, **kwargs):
    return extend_schema(tags=TAGS, summary=summary, description=description, **kwargs)


PLANNER_EVENT_SCHEMA = {
    "list": _doc(
        "List the user's planner events in a date range",
        "Only the logged-in user's events. `start` and `end` are required (ISO 8601); every event overlapping "
        "that range is returned, ordered by start. Not paginated.",
        parameters=[
            OpenApiParameter("start", OpenApiTypes.DATETIME, OpenApiParameter.QUERY, required=True),
            OpenApiParameter("end", OpenApiTypes.DATETIME, OpenApiParameter.QUERY, required=True),
        ],
        responses=_responses({200: PlannerEventSerializer(many=True)}, 400, 403),
    ),
    "create": _doc(
        "Book time in the planner",
        "Link the event to exactly one of `project`, `task`, `requirement` or `requirement_item` the user can "
        "read. `send_invite` is stored but no invite is sent yet.",
        request=PlannerEventSerializer,
        responses=_responses({201: PlannerEventSerializer}, 400, 403),
    ),
    "retrieve": _doc("Get a planner event", responses=_responses({200: PlannerEventSerializer}, 403, 404)),
    "partial_update": _doc(
        "Update a planner event",
        "Send only the fields to change. Setting a different linked object clears the previous link.",
        request=PlannerEventSerializer,
        responses=_responses({200: PlannerEventSerializer}, 400, 403, 404),
    ),
    "destroy": _doc("Delete a planner event", responses=_responses({204: None}, 403, 404)),
}
