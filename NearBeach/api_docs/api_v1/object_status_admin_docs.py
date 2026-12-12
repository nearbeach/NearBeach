"""Swagger/OpenAPI documentation for ObjectStatusAdminViewSet (kept apart so the view stays thin)"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema, inline_serializer
from rest_framework import serializers

from NearBeach.serializers.administration.object_status_serializer import (
    ObjectStatusAdminSerializer,
    ObjectStatusResortSerializer,
)

TAGS = ["Administration - Object Status"]

_DESTINATION = OpenApiParameter(
    name="destination", type=OpenApiTypes.STR, location=OpenApiParameter.PATH,
    enum=["project", "requirement", "requirement_item", "task"],
    description="The kind of object whose statuses these are",
)
_ID = OpenApiParameter(name="id", type=OpenApiTypes.INT, location=OpenApiParameter.PATH, description="The status")

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or `detail` when a rule refuses the change"),
    403: OpenApiResponse(description="Not logged in, or not a superuser"),
    404: OpenApiResponse(description="Status not found"),
}

OBJECT_STATUS_ADMIN_SCHEMA = {
    "list": extend_schema(
        tags=TAGS, summary="List statuses", parameters=[_DESTINATION],
        description="Superusers only. In order - new objects start in the first one.",
        responses={200: ObjectStatusAdminSerializer(many=True), 403: _ERRORS[403]},
    ),
    "create": extend_schema(
        tags=TAGS, summary="Create a status", parameters=[_DESTINATION],
        description="Superusers only. Added at the end of the list.",
        request=ObjectStatusAdminSerializer,
        responses={201: ObjectStatusAdminSerializer, 400: _ERRORS[400], 403: _ERRORS[403]},
    ),
    "partial_update": extend_schema(
        tags=TAGS, summary="Update a status", parameters=[_DESTINATION, _ID],
        description="Superusers only. The order changes through `resort`, not here.",
        request=ObjectStatusAdminSerializer,
        responses={200: ObjectStatusAdminSerializer, **_ERRORS},
    ),
    "destroy": extend_schema(
        tags=TAGS, summary="Delete a status",
        parameters=[
            _DESTINATION, _ID,
            OpenApiParameter(
                name="migration_status", type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, required=True,
                description="The status every object in the deleted one moves to",
            ),
        ],
        description="Superusers only. Soft-deletes the status and moves its objects first. The last status can not be deleted.",
        responses={
            200: inline_serializer("ObjectStatusDeleted", fields={"migrated": serializers.IntegerField()}),
            **_ERRORS,
        },
    ),
    "resort": extend_schema(
        tags=TAGS, summary="Reorder the statuses", parameters=[_DESTINATION],
        description="Superusers only. `order` has to list every status exactly once.",
        request=ObjectStatusResortSerializer,
        responses={200: ObjectStatusAdminSerializer(many=True), 400: _ERRORS[400], 403: _ERRORS[403]},
    ),
}
