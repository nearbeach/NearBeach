from rest_framework import serializers

from NearBeach.models.user import SettingType, UserSetting
from NearBeach.serializers.user_setting.setting_data_serializer import SettingDataSerializer


class UserSettingSerializer(serializers.ModelSerializer):
    """Class containing serializer for User Settings"""

    object_id = serializers.IntegerField(
        required=False,
    )
    setting_data = SettingDataSerializer(
        required=True,
    )
    setting_type = serializers.ChoiceField(
        choices=SettingType.choices,
        required=True,
    )

    class Meta:
        """Meta definition for UserSettingSerializer."""
        model = UserSetting
        fields = [
            "setting_type",
            "setting_data",
            "object_id",
        ]


