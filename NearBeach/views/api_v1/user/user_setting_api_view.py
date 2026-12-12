from django.contrib.auth.decorators import login_required
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from NearBeach.services.UserSettingService import UserSettingService


@extend_schema(
    exclude=True,
)
class UserSettingViewSet(APIView):
    """Class dealing with the user settings data"""

    serializer_class = None

    @staticmethod
    @login_required
    def patch(request, *args, **kwargs):
        """Method to update the user settings"""
        data, http_status = UserSettingService().update(request)

        return Response(
            data=data,
            status=http_status,
        )
