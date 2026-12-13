"""Swagger/OpenAPI documentation for SprintViewSet."""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema

from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.sprint_serializer import (
    SprintCreateSerializer,
    SprintDetailSerializer,
    SprintListSerializer,
    SprintMemberCreateSerializer,
    SprintMemberSerializer,
    SprintSerializer,
)

TAGS = ["Sprints"]

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or a message such as 'A finished sprint can not be changed'"),
    403: OpenApiResponse(description="Not logged in, or no permission for this sprint"),
    404: OpenApiResponse(description="Sprint not found"),
}


def _responses(success, *errors):
    errors = errors or (400, 403, 404)
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _doc(summary, description=None, **kwargs):
    return extend_schema(tags=TAGS, summary=summary, description=description, **kwargs)


SPRINT_SCHEMA = {
    "list": _doc(
        "List sprints",
        "Paginated. Only sprints whose project or requirement the user can reach. Filter with `?search=` and "
        "`?include_closed=true` (finished sprints are hidden otherwise).",
        responses=_responses({200: SprintListSerializer(many=True)}, 403),
    ),
    "create": _doc(
        "Create a sprint",
        "Send `project` OR `requirement` (never both). Needs the sprint permission and edit on the parent. "
        "Start and end dates are required and the end can not be before the start.",
        request=SprintCreateSerializer,
        responses=_responses({201: SprintSerializer}, 400, 403),
    ),
    "retrieve": _doc("Get a sprint and its members", responses=_responses({200: SprintDetailSerializer}, 403, 404)),
    "partial_update": _doc(
        "Update a sprint",
        "Send only the fields to change. Story points are calculated and can not be set.",
        request=SprintSerializer,
        responses=_responses({200: SprintSerializer}),
    ),
    "destroy": _doc(
        "Delete a sprint",
        "Soft delete. A finished sprint can not be deleted. Needs edit (level 2) on the parent.",
        responses=_responses({204: None}),
    ),
    "audit": _doc(
        "List the audit history of a sprint",
        responses=_responses({200: AuditLogSerializer(many=True)}, 403, 404),
    ),
    "start": _doc("Start a sprint", "Draft to Current.", request=None, responses=_responses({200: SprintSerializer})),
    "finish": _doc("Finish a sprint", "Current to Finished. Nothing is moved.", request=None, responses=_responses({200: SprintSerializer})),
    "member": _doc("List the objects in a sprint", responses=_responses({200: SprintMemberSerializer(many=True)}, 403, 404)),
    "member_create": _doc(
        "Add objects to a sprint",
        "Requirement items, projects and tasks. Each must be reachable by the user, not closed, and not already in the sprint.",
        request=SprintMemberCreateSerializer,
        responses=_responses({201: SprintMemberSerializer(many=True)}),
    ),
    "member_delete": _doc(
        "Remove an object from a sprint",
        parameters=[OpenApiParameter(name="member_pk", type=OpenApiTypes.INT, location=OpenApiParameter.PATH, description="ID of the sprint membership")],
        responses=_responses({204: None}),
    ),
    "potential_member": _doc(
        "Search for objects that can be added",
        "`?object_type=requirement_item|project|task&search=`. At most 20 results.",
        responses=_responses({200: SprintMemberSerializer(many=True)}),
    ),
}
