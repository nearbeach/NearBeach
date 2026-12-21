from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.scheduled_object_docs import SCHEDULED_OBJECT_SCHEMA
from NearBeach.decorators.check_user_permissions.scheduled_object_permission import scheduled_object_permission
from NearBeach.models.misc.misc import ScheduledObject
from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.scheduled_object_serializer import (
    ScheduledObjectListSerializer,
    ScheduledObjectSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.ScheduledObjectService import ScheduledObjectService


@apply_schema(SCHEDULED_OBJECT_SCHEMA)
class ScheduledObjectViewSet(viewsets.ModelViewSet):
    queryset = ScheduledObject.objects.filter(is_deleted=False)
    serializer_class = ScheduledObjectSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = (MultiPartParser, JSONParser, FormParser)

    @scheduled_object_permission(min_permission_level=3)
    def create(self, request, *args, **kwargs) -> Response:
        data, http_status = ScheduledObjectService(destination="scheduled_object", location_id=0).create(request)
        return Response(data=data, status=http_status)

    @scheduled_object_permission(min_permission_level=1)
    def list(self, request, *args, **kwargs) -> Response:
        results = ScheduledObjectService(destination="scheduled_object", location_id=0).get_object_list(request)

        page = self.paginate_queryset(results)
        if page is not None:
            return self.get_paginated_response(ScheduledObjectListSerializer(page, many=True).data)

        return Response(data={"Issue with pagination of object"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @scheduled_object_permission(min_permission_level=1)
    def retrieve(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = ScheduledObjectService(destination="scheduled_object", location_id=pk).retrieve(request)
        return Response(data=data, status=http_status)

    @scheduled_object_permission(min_permission_level=2)
    def partial_update(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = ScheduledObjectService(destination="scheduled_object", location_id=pk).update(request)
        return Response(data=data, status=http_status)

    @scheduled_object_permission(min_permission_level=4)
    def destroy(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = ScheduledObjectService(destination="scheduled_object", location_id=pk).delete(request)
        return Response(data=data, status=http_status)

    @scheduled_object_permission(min_permission_level=1)
    @action(methods=["GET"], detail=True, url_path="audit")
    def audit(self, request, pk, *args, **kwargs) -> Response:
        page = self.paginate_queryset(AuditService.get_list("scheduled_object", pk))
        if page is not None:
            return self.get_paginated_response(AuditLogSerializer(page, many=True).data)

        return Response(data={"Issue with pagination of object"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
