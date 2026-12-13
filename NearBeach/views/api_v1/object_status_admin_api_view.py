from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.object_status_admin_docs import OBJECT_STATUS_ADMIN_SCHEMA
from NearBeach.services.administration.ObjectStatusService import ObjectStatusService
from NearBeach.utils.api.permissions import IsSuperUser


@apply_schema(OBJECT_STATUS_ADMIN_SCHEMA)
class ObjectStatusAdminViewSet(viewsets.ViewSet):
    """Administer the statuses of projects, tasks, requirements and requirement items - superusers only"""
    permission_classes = [IsSuperUser]

    @staticmethod
    def _service(destination, pk=0):
        return ObjectStatusService(destination=destination, location_id=pk)

    def list(self, request, destination, *args, **kwargs):
        data, http_status = self._service(destination).get_list(request)

        return Response(data=data, status=http_status)

    def create(self, request, destination, *args, **kwargs):
        data, http_status = self._service(destination).create(request)

        return Response(data=data, status=http_status)

    def partial_update(self, request, destination, pk, *args, **kwargs):
        data, http_status = self._service(destination, pk).update(request)

        return Response(data=data, status=http_status)

    def destroy(self, request, destination, pk, *args, **kwargs):
        data, http_status = self._service(destination, pk).delete(request)

        return Response(data=data, status=http_status)

    @action(methods=["POST"], detail=False, url_path="resort")
    def resort(self, request, destination, *args, **kwargs):
        data, http_status = self._service(destination).resort(request)

        return Response(data=data, status=http_status)
