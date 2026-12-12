from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.gdpr_admin_docs import GDPR_ADMIN_SCHEMA
from NearBeach.services.administration.GdprService import GdprService
from NearBeach.utils.api.permissions import IsSuperUser


@apply_schema(GDPR_ADMIN_SCHEMA)
class GdprAdminViewSet(viewsets.ViewSet):
    """The GDPR wizard - find a customer, organisation or user, review what is held, and erase it. Superusers only"""
    permission_classes = [IsSuperUser]

    @action(methods=["GET"], detail=False, url_path="search")
    def search(self, request, *args, **kwargs):
        data, http_status = GdprService.search(request)

        return Response(data=data, status=http_status)

    @action(methods=["GET"], detail=False, url_path="preview")
    def preview(self, request, *args, **kwargs):
        data, http_status = GdprService.preview(request)

        return Response(data=data, status=http_status)

    @action(methods=["POST"], detail=False, url_path="erase")
    def erase(self, request, *args, **kwargs):
        data, http_status = GdprService.erase(request)

        return Response(data=data, status=http_status)
