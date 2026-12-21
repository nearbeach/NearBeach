from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from NearBeach.decorators.check_user_permissions.object_permission import object_permission
from NearBeach.services.kanban_board.KanbanPropertyService import KanbanPropertyService


class KanbanPropertyViewSet(viewsets.ViewSet):
    """Shared by the kanban column and level endpoints; the permission is the kanban board's"""

    serializer_class = None
    destination = ""

    def _service(self, kanban_board_id: int, pk=0) -> KanbanPropertyService:
        return KanbanPropertyService(destination=self.destination, location_id=pk, parent_id=kanban_board_id)

    @object_permission(min_permission_level=3)
    def create(self, request, kanban_board_id, *args, **kwargs) -> Response:
        data, http_status = self._service(kanban_board_id).create(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=4)
    def destroy(self, request, kanban_board_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(kanban_board_id, int(pk)).delete(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=1)
    def list(self, request, kanban_board_id, *args, **kwargs) -> Response:
        data, http_status = self._service(kanban_board_id).get_list(request)
        return Response(data=data, status=http_status)

    @object_permission(min_permission_level=2)
    def partial_update(self, request, kanban_board_id, pk, *args, **kwargs) -> Response:
        data, http_status = self._service(kanban_board_id, int(pk)).update(request)
        return Response(data=data, status=http_status)

    @action(detail=False, methods=["post"], url_path="resort")
    @object_permission(min_permission_level=2)
    def resort(self, request, kanban_board_id, *args, **kwargs) -> Response:
        data, http_status = self._service(kanban_board_id).resort(request)
        return Response(data=data, status=http_status)


@extend_schema(exclude=True)
class KanbanColumnViewSet(KanbanPropertyViewSet):
    destination = "kanban_column"


@extend_schema(exclude=True)
class KanbanLevelViewSet(KanbanPropertyViewSet):
    destination = "kanban_level"
