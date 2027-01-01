from rest_framework import serializers
from NearBeach.serializers.enum_serializer import EnumField
from NearBeach.utils.enums.status_enums import ObjectHigherOrderStatus


class GenericStatusSerializer(serializers.Serializer):
    """Represents any status object, regardless of its model"""

    id = serializers.IntegerField()
    status = serializers.CharField()
    higher_order_status = EnumField(enum=ObjectHigherOrderStatus)
