from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.diagnostic_docs import DIAGNOSTIC_SCHEMA
from NearBeach.services.administration.DiagnosticService import DiagnosticService
from NearBeach.utils.api.permissions import IsSuperUser


@apply_schema(DIAGNOSTIC_SCHEMA)
class DiagnosticViewSet(viewsets.ViewSet):
    """Administration diagnostics - superusers only"""
    permission_classes = [IsSuperUser]

    @staticmethod
    def list(request, *args, **kwargs):
        data, http_status = DiagnosticService.get_configuration()

        return Response(data=data, status=http_status)

    @action(methods=["POST"], detail=False, url_path="email_test")
    def email_test(self, request, *args, **kwargs):
        data, http_status = DiagnosticService.send_test_email(request)

        return Response(data=data, status=http_status)

    @action(methods=["POST"], detail=False, url_path="upload_test")
    def upload_test(self, request, *args, **kwargs):
        data, http_status = DiagnosticService.run_upload_test(request)

        return Response(data=data, status=http_status)
