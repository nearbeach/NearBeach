from django.utils import timezone

from rest_framework import status

from NearBeach.models import UserSetting
from NearBeach.serializers.user_setting.user_setting_serializer import UserSettingSerializer
from NearBeach.services.abstraction.object_services_abstraction import ServiceResponse, AuthenticatedRequest


class UserSettingService:
    """Service to help manage user settings"""
    @staticmethod
    def update(request: AuthenticatedRequest) -> ServiceResponse:
        # Serialize the data
        serializer = UserSettingSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Get object id if it exists
        object_id = serializer.validated_data.get("object_id")

        # Find the user settings if exists
        user_setting_update = UserSetting.objects.filter(
            username=request.user,
            setting_type=serializer.validated_data["setting_type"],
            object_id=object_id,
        )

        # If it exists, then update. Otherwise, create
        if user_setting_update.exists():
            user_setting_update.update(
                setting_data=serializer.validated_data["setting_data"],
                date_modified=timezone.now(),
            )
        else:
            UserSetting.objects.create(
                username=request.user,
                setting_type=serializer.validated_data["setting_type"],
                setting_data=serializer.validated_data["setting_data"],
                object_id=object_id,
                date_created=timezone.now(),
                date_modified=timezone.now(),
            )

        return {}, status.HTTP_200_OK
