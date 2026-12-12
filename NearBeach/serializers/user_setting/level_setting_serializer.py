from rest_framework import serializers


class LevelSettingSerializer(serializers.Serializer):
    """Class containing serializer for Level Settings"""

    level_id = serializers.IntegerField()
    is_collapsed = serializers.BooleanField(
        required=False,
        default=False,
    )
