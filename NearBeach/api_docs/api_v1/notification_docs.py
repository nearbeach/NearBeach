"""Swagger/OpenAPI documentation for NotificationViewSet (kept apart so the view stays thin)"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema

from NearBeach.serializers.notification_serializer import (
    ActiveNotificationSerializer,
    NotificationSerializer,
)

TAGS = ["Notification"]

_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors"),
    403: OpenApiResponse(description="Not logged in, or not a superuser"),
    404: OpenApiResponse(description="Notification not found"),
}

_LOCATION = OpenApiParameter(
    name="location",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    enum=["dashboard", "login"],
    description="Where the notifications will be shown. Defaults to dashboard.",
)


def _responses(success, *errors):
    errors = errors or (400, 403, 404)
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _doc(summary, description=None, **kwargs):
    return extend_schema(tags=TAGS, summary=summary, description=description, **kwargs)


NOTIFICATION_SCHEMA = {
    "list": _doc(
        "List notifications",
        "Superusers only. Paginated, ordered by header. Filter with `?search=` - every word must appear in "
        "the header or message.",
        responses=_responses({200: NotificationSerializer(many=True)}, 403),
    ),
    "create": _doc(
        "Create a notification",
        "Superusers only. It shows between `start_date` and `end_date` on the chosen `location`.",
        responses=_responses({201: NotificationSerializer}, 400, 403),
    ),
    "retrieve": _doc("Get a notification", responses=_responses({200: NotificationSerializer}, 403, 404)),
    "partial_update": _doc(
        "Update a notification",
        request=NotificationSerializer,
        responses=_responses({200: NotificationSerializer}, 400, 403, 404),
    ),
    "destroy": _doc("Delete a notification", "Soft-deletes it.", responses=_responses({204: None}, 403, 404)),
    "active": _doc(
        "Notifications to show now",
        "Any logged in user. Notifications inside their start/end window for the location (or for all).",
        parameters=[_LOCATION],
        responses=_responses({200: ActiveNotificationSerializer(many=True)}, 403),
    ),
    "login_notifications": _doc(
        "Notifications for the login screen",
        "Public - the login page loads this before anyone is logged in. Returns only id, header and message.",
        responses={200: ActiveNotificationSerializer(many=True)},
    ),
}
