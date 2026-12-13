"""Swagger/OpenAPI documentation for the administration viewsets (kept apart so the views stay thin)"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema

from NearBeach.serializers.administration.group_serializer import GroupAdminSerializer
from NearBeach.serializers.administration.permission_set_serializer import PermissionSetSerializer
from NearBeach.serializers.administration.user_group_serializer import (
    UserGroupCreateSerializer,
    UserGroupSerializer,
    UserGroupUpdateSerializer,
)
from NearBeach.serializers.administration.user_serializer import UserAdminSerializer, UserPasswordSerializer

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or `detail` when a rule refuses the change"),
    403: OpenApiResponse(description="Not logged in, or the administration level is too low"),
    404: OpenApiResponse(description="Not found"),
}

_SEARCH = OpenApiParameter(
    name="search", type=OpenApiTypes.STR, location=OpenApiParameter.QUERY,
    description="Every word has to match.",
)


def _responses(success, *errors):
    errors = errors or (400, 403, 404)
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _schema(tag, noun, serializer, field, extra=None):
    """The five standard operations - levels are 1 view, 2 edit, 3 create, 4 delete on `field`"""
    return {
        "list": extend_schema(
            tags=[tag], summary=f"List {noun}s", parameters=[_SEARCH],
            description=f"Paginated. Needs level 1 of `{field}` (or `administration_assign_user_to_group`), or a superuser.",
            responses=_responses({200: serializer(many=True)}, 403),
        ),
        "create": extend_schema(
            tags=[tag], summary=f"Create a {noun}", description=f"Needs level 3 of `{field}`, or a superuser.",
            responses=_responses({201: serializer}, 400, 403),
        ),
        "retrieve": extend_schema(
            tags=[tag], summary=f"Get a {noun}", responses=_responses({200: serializer}, 403, 404),
        ),
        "partial_update": extend_schema(
            tags=[tag], summary=f"Update a {noun}", description=f"Needs level 2 of `{field}`, or a superuser.",
            request=serializer, responses=_responses({200: serializer}, 400, 403, 404),
        ),
        **(extra or {}),
    }


def _destroy(tag, noun, field):
    return extend_schema(
        tags=[tag], summary=f"Delete a {noun}", description=f"Soft-deletes it. Needs level 4 of `{field}`, or a superuser.",
        responses=_responses({204: None}, 400, 403, 404),
    )


PERMISSION_SET_ADMIN_SCHEMA = _schema(
    "Administration - Permission Set", "permission set", PermissionSetSerializer, "administration_create_permission_set",
    {"destroy": _destroy("Administration - Permission Set", "permission set", "administration_create_permission_set")},
)
GROUP_ADMIN_SCHEMA = _schema(
    "Administration - Group", "group", GroupAdminSerializer, "administration_create_group",
    {"destroy": _destroy("Administration - Group", "group", "administration_create_group")},
)
USER_ADMIN_SCHEMA = _schema(
    "Administration - User", "user", UserAdminSerializer, "administration_create_user",
    {
        "password": extend_schema(
            tags=["Administration - User"], summary="Reset a user's password",
            description="Needs level 2 of `administration_create_user`. Only a superuser can reset a superuser's password.",
            request=UserPasswordSerializer, responses=_responses({204: None}, 400, 403, 404),
        ),
    },
)
USER_GROUP_ADMIN_SCHEMA = {
    "list": extend_schema(
        tags=["Administration - User Permission"], summary="List who is in which group",
        parameters=[
            OpenApiParameter(name=name, type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description=f"Only this {name}")
            for name in ("user", "group", "permission_set")
        ],
        responses=_responses({200: UserGroupSerializer(many=True)}, 403),
    ),
    "create": extend_schema(
        tags=["Administration - User Permission"], summary="Add users to groups",
        description="Needs level 3 of `administration_assign_user_to_group`. Every user is added to every group with "
        "every permission set; combinations that already exist are skipped. Returns the rows created.",
        request=UserGroupCreateSerializer, responses=_responses({201: UserGroupSerializer(many=True)}, 400, 403),
    ),
    "partial_update": extend_schema(
        tags=["Administration - User Permission"], summary="Change group leader",
        description="Needs level 2 of `administration_assign_user_to_group`.",
        request=UserGroupUpdateSerializer, responses=_responses({200: UserGroupSerializer}, 400, 403, 404),
    ),
    "destroy": extend_schema(
        tags=["Administration - User Permission"], summary="Remove a user from a group",
        description="Needs level 4 of `administration_assign_user_to_group`.",
        responses=_responses({204: None}, 400, 403, 404),
    ),
}
