from rest_framework import serializers

from NearBeach.serializers.user_setting.level_setting_serializer import LevelSettingSerializer


class UserSettingSerializer(serializers.Serializer):
    """Class containing serializer for User Settings"""

    can_drag_cards = serializers.BooleanField(
        default=True,
        required=False,
    )
    levels = LevelSettingSerializer(
        allow_null=True,
        many=True,
        required=False,
    )
