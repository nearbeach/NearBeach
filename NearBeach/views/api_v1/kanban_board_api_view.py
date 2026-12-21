from NearBeach.decorators.check_user_permissions.destination_permission import destination_permission
from NearBeach.decorators.check_user_permissions.object_permission import object_permission
from NearBeach.serializers.kanban_board.kanban_board_serializer import KanbanBoardSerializer
from NearBeach.services.GroupService import GroupService
from NearBeach.services.PublicLinkService import PublicLinkService
from NearBeach.services.UserService import UserService
from NearBeach.services.kanban_board.KanbanBoardServices import KanbanBoardService
from NearBeach.models import KanbanBoard
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, JSONParser, FormParser
from rest_framework.response import Response

from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest


@extend_schema(
    exclude=True,
)
class KanbanBoardViewSet(viewsets.ModelViewSet):
    queryset = KanbanBoard.objects.filter(is_deleted=False)
    serializer_class = KanbanBoardSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = (MultiPartParser, JSONParser, FormParser)


    @staticmethod
    @destination_permission(min_permission_level=3)
    def create(request, *args, **kwargs) -> Response:
        kanban_board_service = KanbanBoardService(destination="kanban_board", location_id=0)
        data, http_status = kanban_board_service.create(request)

        return Response(
            data=data,
            status=http_status,
        )

    @staticmethod
    @object_permission(min_permission_level=4)
    def destroy(request: AuthenticatedRequest, pk, *args, **kwargs):
        kanban_board_service = KanbanBoardService(destination="kanban_board", location_id=pk)
        data, http_status = kanban_board_service.delete(request)

        return Response(
            data=data,
            status=http_status,
        )


    @object_permission(min_permission_level=1)
    @action(
        methods=["GET"],
        detail=True,
        url_path="groups"
    )
    def groups_list(self, _, pk, *args, **kwargs) -> Response:
        group_service = GroupService(destination="kanban_board", location_id=0, parent_id=pk)
        data, http_status = group_service.get_list(_)

        return Response(
            data=data,
            status=http_status,
        )

    @object_permission(min_permission_level=2)
    @groups_list.mapping.post
    def groups_list_create(self, request, pk, *args, **kwargs) -> Response:
        # Create a new connection first
        group_service = GroupService(destination="kanban_board", location_id=0, parent_id=pk)
        data, http_status = group_service.create(request)

        # Check results
        if http_status != status.HTTP_201_CREATED:
            return Response(
                data=data,
                status=http_status,
            )

        # Utilise the get list method and send back the complete list
        data, http_status = group_service.get_list(request)

        return Response(
            data=data,
            status=status.HTTP_201_CREATED if http_status == status.HTTP_200_OK else http_status,
        )

    @object_permission(min_permission_level=2)
    @action(
        methods=["DELETE"],
        detail=True,
        url_path=r"groups/(?P<group_pk>\d+)",
    )
    def groups_list_delete(self, request, pk, group_pk, *args, **kwargs) -> Response:
        # Delete a group
        group_service = GroupService(destination="kanban_board", location_id=group_pk, parent_id=pk)
        data, http_status = group_service.delete(request)

        # If you cannot delete - notify the user
        if http_status != status.HTTP_204_NO_CONTENT:
            return Response(
                data=data,
                status=http_status,
            )

        # Utilise the get list method and send back the complete list
        data, http_status = group_service.get_list(request)

        return Response(
            data=data,
            status=http_status,
        )

    @destination_permission(min_permission_level=1)
    def list(self, request, *args, **kwargs) -> Response:
        """Method for getting a list of all projects through search"""
        kanban_board_service = KanbanBoardService(destination="kanban_board", location_id=0)
        kanban_board_results = kanban_board_service.get_object_list(request)

        page = self.paginate_queryset(kanban_board_results)
        if page is not None:
            serializer = KanbanBoardSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        return Response(
            data={"Issue with pagination of object"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @staticmethod
    @object_permission(min_permission_level=2)
    def partial_update(request, pk, *args, **kwargs) -> Response:
        kanban_board_service = KanbanBoardService(destination="kanban_board", location_id=pk)
        data, http_status = kanban_board_service.update(request)

        return Response(
            data=data,
            status=http_status,
        )


    @object_permission(min_permission_level=1)
    @action(
        methods=["GET"],
        detail=True,
        url_path="public_link",
        pagination_class=None,
    )
    def public_link(self, request, pk, *args, **kwargs):
        public_link_service = PublicLinkService(destination="kanban_board", location_id=0, parent_id=pk)
        data, http_status = public_link_service.get_list(request)

        return Response(
            data=data,
            status=http_status,
        )

    @object_permission(min_permission_level=2)
    @public_link.mapping.post
    def public_link_create(self, request, pk, *args, **kwargs):
        public_link_service = PublicLinkService(destination="kanban_board", location_id=0, parent_id=pk)
        data, http_status = public_link_service.create(request)

        return Response(
            data=data,
            status=http_status,
        )

    @object_permission(min_permission_level=2)
    @action(
        methods=["DELETE"],
        detail=True,
        url_path=r"public_link/(?P<public_link_pk>[0-9a-fA-F-]{36})"
    )
    def public_link_delete(self, request, pk, public_link_pk, *args, **kwargs):
        public_link_service = PublicLinkService(
            destination="kanban_board",
            location_id=public_link_pk,
            parent_id=pk,
        )
        data, http_status = public_link_service.delete(request)

        return Response(
            data=data,
            status=http_status,
        )

    @object_permission(min_permission_level=2)
    @public_link_delete.mapping.patch
    def public_link_update(self, request, pk, public_link_pk, *args, **kwargs):
        public_link_service = PublicLinkService(
            destination="kanban_board",
            location_id=public_link_pk,
            parent_id=pk,
        )
        data, http_status = public_link_service.update(request)

        return Response(
            data=data,
            status=http_status,
        )

    @staticmethod
    @object_permission(min_permission_level=1)
    def retrieve(request, pk, *args, **kwargs) -> Response:
        kanban_board_service = KanbanBoardService(destination="kanban_board", location_id=pk)
        data, http_status = kanban_board_service.retrieve(request)

        return Response(
            data=data,
            status=http_status,
        )

    @object_permission(min_permission_level=2)
    @action(methods=["POST"], detail=True, url_path="users")
    def users_list_create(self, request, pk, *args, **kwargs) -> Response:
        # Create a new connection first
        user_service = UserService(destination="kanban_board", location_id=0, parent_id=pk)
        data, http_status = user_service.create(request)

        return Response(
            data=data,
            status=http_status,
        )

    @object_permission(min_permission_level=2)
    @action(methods=["DELETE"], detail=True, url_path=r"users/(?P<user_pk>\d+)")
    def users_list_delete(self, request, pk, user_pk, *args, **kwargs) -> Response:
        # Delete user
        user_service = UserService(destination="kanban_board", location_id=user_pk, parent_id=pk)
        data, http_status = user_service.delete(request)

        return Response(
            data=data,
            status=http_status,
        )
