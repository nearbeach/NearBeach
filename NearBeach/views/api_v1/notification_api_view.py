from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.notification_docs import NOTIFICATION_SCHEMA
from NearBeach.models.misc.misc import Notification
from NearBeach.serializers.notification_serializer import (
    ActiveNotificationSerializer,
    NotificationSerializer,
)
from NearBeach.services.NotificationService import NotificationService
from NearBeach.utils.api.permissions import IsSuperUser
from NearBeach.utils.enums.notification_enums import NotificationLocation


@apply_schema(NOTIFICATION_SCHEMA)
class NotificationViewSet(viewsets.ModelViewSet):
    """Administration notifications - superusers manage them, everyone reads the active ones"""
    queryset = Notification.objects.filter(is_deleted=False)
    serializer_class = NotificationSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    permission_classes = [IsSuperUser]

    @staticmethod
    def create(request, *args, **kwargs):
        data, http_status = NotificationService(destination="notification", location_id=0).create(request)

        return Response(data=data, status=http_status)

    @staticmethod
    def destroy(request, pk, *args, **kwargs):
        data, http_status = NotificationService(destination="notification", location_id=pk).delete(request, None)

        return Response(data=data, status=http_status)

    def list(self, request, *args, **kwargs):
        results = NotificationService(destination="notification", location_id=0).get_list(request)

        page = self.paginate_queryset(results)
        if page is not None:
            return self.get_paginated_response(NotificationSerializer(page, many=True).data)

        return Response(
            data={"Issue with pagination of object"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @staticmethod
    def partial_update(request, pk, *args, **kwargs):
        data, http_status = NotificationService(destination="notification", location_id=pk).update(request, None)

        return Response(data=data, status=http_status)

    @staticmethod
    def retrieve(request, pk, *args, **kwargs):
        data, http_status = NotificationService(destination="notification", location_id=pk).retrieve()

        return Response(data=data, status=http_status)

    @action(
        methods=["GET"],
        detail=False,
        url_path="active",
        permission_classes=[IsAuthenticated],
        pagination_class=None,
    )
    def active(self, request, *args, **kwargs):
        location = request.query_params.get("location", str(NotificationLocation.DASHBOARD))
        if location not in (NotificationLocation.DASHBOARD, NotificationLocation.LOGIN):
            return Response(data={"location": ["Not a valid location"]}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            ActiveNotificationSerializer(NotificationService.get_active(location), many=True).data
        )

    @action(
        methods=["GET"],
        detail=False,
        url_path="login",
        authentication_classes=[],
        permission_classes=[AllowAny],
        throttle_classes=[],  # Public, read-only, and loaded on every visit to the login page
        pagination_class=None,
    )
    def login_notifications(self, request, *args, **kwargs):
        return Response(
            ActiveNotificationSerializer(
                NotificationService.get_active(str(NotificationLocation.LOGIN)), many=True
            ).data
        )
