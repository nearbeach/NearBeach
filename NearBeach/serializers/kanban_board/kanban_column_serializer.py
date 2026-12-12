from rest_framework import serializers
from NearBeach.models import KanbanColumn


class KanbanColumnSerializer(serializers.ModelSerializer):
    """Class containing serializer base for all objects"""

    id = serializers.IntegerField(
        read_only=True,
    )
    name = serializers.CharField(
        max_length=255,
        required=True,
    )
    sort_number = serializers.IntegerField(
        required=False,
    )

    class Meta:
        model = KanbanColumn

        fields = [
            "id",
            "name",
            "property",
            "sort_number",
        ]
