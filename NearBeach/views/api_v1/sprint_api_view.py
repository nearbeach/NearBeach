from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.sprint_docs import SPRINT_SCHEMA
from NearBeach.decorators.check_user_permissions.object_permission import object_permission
from NearBeach.models.sprint.sprint import Sprint
from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.sprint_serializer import SprintListSerializer, SprintSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest
from NearBeach.services.sprint.SprintMemberService import SprintMemberService
from NearBeach.services.sprint.SprintService import SprintService
from NearBeach.utils.enums.status_enums import SprintStatus


@apply_schema(SPRINT_SCHEMA)
class SprintViewSet(viewsets.ModelViewSet):
    """Sprints. Object level permission is the level on the sprint's project or requirement (see get_parent_object)"""
    queryset = Sprint.objects.filter(is_deleted=False)
    serializer_class = SprintSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = (MultiPartParser, JSONParser, FormParser)

    # A sprint has no permission level of its own - it takes the level on its project or requirement. That is
    # checked in the service for create (the parent is in the body) and in get_list for the list.
    @staticmethod
    def create(request, *args, **kwargs) -> Response:
        data, http_status = SprintService(destination="sprint", location_id=0).create(request)
        return Response(data=data, status=http_status)

    def list(self, request, *args, **kwargs) -> Response:
        results = SprintService(destination="sprint", location_id=0).get_object_list(request)

        page = self.paginate_queryset(results)
        if page is not None:
            return self.get_paginated_response(SprintListSerializer(page, many=True).data)

        return Response(
            data={"Issue with pagination of object"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @staticmethod
    @object_permission(min_permission_level=1)
    def retrieve(request: AuthenticatedRequest, pk, *args, user_level: int = 0, **kwargs) -> Response:
        data, http_status = SprintService(destination="sprint", location_id=pk).retrieve(request)
        if isinstance(data, dict):
            # The level on the parent - the page uses it to hide what the user can not do (the API still enforces it)
            data["user_level"] = user_level
        return Response(data=data, status=http_status)

    @staticmethod
    @object_permission(min_permission_level=2)
    def partial_update(request: AuthenticatedRequest, pk, *args, **kwargs) -> Response:
        data, http_status = SprintService(destination="sprint", location_id=pk).update(request)
        return Response(data=data, status=http_status)

    @staticmethod
    @object_permission(min_permission_level=2)
    def destroy(request: AuthenticatedRequest, pk, *args, **kwargs) -> Response:
        data, http_status = SprintService(destination="sprint", location_id=pk).delete(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=1)
    @action(methods=["GET"], detail=True, url_path="audit")
    def audit(self, request, pk, *args, **kwargs) -> Response:
        page = self.paginate_queryset(AuditService.get_list("sprint", pk))
        if page is not None:
            return self.get_paginated_response(AuditLogSerializer(page, many=True).data)

        return Response(
            data={"Issue with pagination of object"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @object_permission(min_permission_level=2)
    @action(methods=["POST"], detail=True, url_path="start")
    def start(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = SprintService(destination="sprint", location_id=pk).transition(
            request, SprintStatus.DRAFT, SprintStatus.CURRENT
        )
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    @action(methods=["POST"], detail=True, url_path="finish")
    def finish(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = SprintService(destination="sprint", location_id=pk).transition(
            request, SprintStatus.CURRENT, SprintStatus.FINISHED
        )
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=1)
    @action(methods=["GET"], detail=True, url_path="member", pagination_class=None)
    def member(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = SprintMemberService(destination="sprint", location_id=0, parent_id=pk).get_list(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    @member.mapping.post
    def member_create(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = SprintMemberService(destination="sprint", location_id=0, parent_id=pk).create(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    @action(methods=["DELETE"], detail=True, url_path=r"member/(?P<member_pk>\d+)")
    def member_delete(self, request, pk, member_pk, *args, **kwargs) -> Response:
        data, http_status = SprintMemberService(destination="sprint", location_id=member_pk, parent_id=pk).delete(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=1)
    @action(methods=["GET"], detail=True, url_path="potential_member", pagination_class=None)
    def potential_member(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = SprintMemberService(destination="sprint", location_id=0, parent_id=pk).potential(request)
        return Response(data=data, status=http_status)
