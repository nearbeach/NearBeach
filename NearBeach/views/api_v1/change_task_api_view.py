from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.change_task_docs import CHANGE_TASK_SCHEMA
from NearBeach.decorators.check_user_permissions.object_permission import object_permission
from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.change_task_serializer import ChangeTaskSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.request_for_change.ChangeTaskService import ChangeTaskService


@apply_schema(CHANGE_TASK_SCHEMA)
class ChangeTaskViewSet(viewsets.ModelViewSet):
    """The change tasks (run sheet) of a request for change.

    A change task has no groups of its own: every permission check is made against the request for change in the url.
    """

    queryset = ChangeTask.objects.filter(is_deleted=False)
    serializer_class = ChangeTaskSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = (MultiPartParser, JSONParser, FormParser)
    # A run sheet is short - it comes back as one list. (The audit action brings its own pagination)
    pagination_class = None

    @staticmethod
    def _service(request_for_change_id, pk=0) -> ChangeTaskService:
        return ChangeTaskService(destination="request_for_change", location_id=pk, parent_id=request_for_change_id)

    @object_permission(min_permission_level=1)
    @action(
        methods=["GET"],
        detail=True,
        url_path="audit",
        pagination_class=PageNumberPagination,
    )
    def audit(self, request, request_for_change_id, pk, *args, **kwargs) -> Response:
        # The decorator has already checked the change task belongs to the request for change in the url
        results = AuditService.get_list("change_task", pk)

        page = self.paginate_queryset(results)
        if page is not None:
            return self.get_paginated_response(AuditLogSerializer(page, many=True).data)

        return Response(
            data={"Issue with pagination of object"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @object_permission(min_permission_level=2)
    @action(methods=["POST"], detail=True, url_path="block")
    def block(self, request, request_for_change_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id, pk).add_block(request)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    @action(methods=["DELETE"], detail=True, url_path=r"block/(?P<blocker_pk>\d+)")
    def block_delete(self, request, request_for_change_id, pk, blocker_pk, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id, pk).remove_block(request, blocker_pk)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    def create(self, request, request_for_change_id, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id).create(request)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=4)
    def destroy(self, request, request_for_change_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id, pk).delete(request)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=1)
    def list(self, request, request_for_change_id, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id).get_list(request)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    def partial_update(self, request, request_for_change_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id, pk).update(request)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=1)
    def retrieve(self, request, request_for_change_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id, pk).retrieve(request)

        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    @action(methods=["POST"], detail=True, url_path="status")
    def change_status(self, request, request_for_change_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(request_for_change_id, pk).change_status(request)

        return Response(data=data, status=http_status)
