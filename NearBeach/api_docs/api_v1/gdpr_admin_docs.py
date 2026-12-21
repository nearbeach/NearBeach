"""Swagger/OpenAPI documentation for GdprAdminViewSet (kept apart so the view stays thin)"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema, inline_serializer
from rest_framework import serializers

from NearBeach.serializers.administration.gdpr_serializer import (
    GDPR_TYPES,
    GdprEraseSerializer,
)

TAGS = ["Administration - GDPR"]

_TYPE = OpenApiParameter(
    name="type", type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, required=True, enum=list(GDPR_TYPES),
)
_FORBIDDEN = OpenApiResponse(description="Not logged in, or not a superuser")

# The kind of object -> the suffix that keeps each generated serializer name unique
_GROUP_NAMES = {
    "project": "Project",
    "requirement": "Requirement",
    "requirement_item": "RequirementItem",
    "task": "Task",
}


def _groups(name):
    item_fields: dict[str, serializers.Field] = {
        "id": serializers.IntegerField(),
        "title": serializers.CharField(),
        "status": serializers.CharField(),
        "parent_id": serializers.IntegerField(allow_null=True),
    }

    return inline_serializer(
        name,
        fields={
            kind: inline_serializer(f"{name}{suffix}", many=True, fields=dict(item_fields))
            for kind, suffix in _GROUP_NAMES.items()
        },
    )

PREVIEW_SERIALIZER = inline_serializer(
    "GdprPreview",
    fields={
        "type": serializers.CharField(),
        "id": serializers.IntegerField(),
        "user_action_required": _groups("GdprActionRequired"),
        "data_to_be_deleted": _groups("GdprToBeDeleted"),
        "will_also_delete": inline_serializer(
            "GdprAlsoDeleted", many=True, fields={"label": serializers.CharField(), "count": serializers.IntegerField()}
        ),
        "repointed": serializers.IntegerField(required=False),
    },
)

GDPR_ADMIN_SCHEMA = {
    "search": extend_schema(
        tags=TAGS, summary="Find a customer, organisation or user",
        description="Superusers only. Up to 25 matches, including soft-deleted customers and organisations. Every "
        "word has to match. You can not find yourself - nobody erases themselves.",
        parameters=[
            _TYPE,
            OpenApiParameter(name="search", type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, required=False),
        ],
        responses={
            200: inline_serializer(
                "GdprSearchResult", many=True, fields={"value": serializers.IntegerField(), "label": serializers.CharField()}
            ),
            400: OpenApiResponse(description="Unknown type"),
            403: _FORBIDDEN,
        },
    ),
    "preview": extend_schema(
        tags=TAGS, summary="Review what an erasure would do",
        description="Superusers only. `user_action_required` lists objects whose title or description mention the "
        "person - they may be overwritten. `data_to_be_deleted` lists the objects linked to them (for an organisation: "
        "its own, which are deleted with it). `will_also_delete` counts everything else that goes. Nothing is changed.",
        parameters=[_TYPE, OpenApiParameter(name="id", type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, required=True)],
        responses={
            200: PREVIEW_SERIALIZER,
            400: OpenApiResponse(description="Bad type or id, or the user is yourself"),
            403: _FORBIDDEN,
            404: OpenApiResponse(description="Not found"),
        },
    ),
    "erase": extend_schema(
        tags=TAGS, summary="Erase a customer, organisation or user",
        description="Superusers only. **Permanent.** `confirmation` has to be `Deleting <type>`. The four lists are the "
        "objects (from the preview's `user_action_required`) to overwrite the person's name and email in. Files "
        "stored for the erased people are deleted, their audit entries lose their values, and the erasure is "
        "recorded without personal data.",
        request=GdprEraseSerializer,
        responses={
            200: inline_serializer(
                "GdprErased",
                fields={
                    "overwritten": serializers.IntegerField(),
                    "files_deleted": serializers.IntegerField(),
                    "files_failed": serializers.IntegerField(),
                },
            ),
            400: OpenApiResponse(description="Invalid input, wrong confirmation, or the user is yourself"),
            403: _FORBIDDEN,
            404: OpenApiResponse(description="Not found"),
        },
    ),
}
