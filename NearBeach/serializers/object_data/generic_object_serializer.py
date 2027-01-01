from rest_framework import serializers
from NearBeach.serializers.object_data.status.generic_status_serializer import GenericStatusSerializer


class GenericObjectSerializer(serializers.Serializer):
    """An object that can be linked to - just enough to identify it"""
    id = serializers.IntegerField(
        read_only=True,
    )
    status = GenericStatusSerializer(
        source="object_status",
        read_only=True,
        many=False,
    )
    title = serializers.CharField(
        read_only=True,
    )
    object_type = serializers.CharField(
        read_only=True,
    )
