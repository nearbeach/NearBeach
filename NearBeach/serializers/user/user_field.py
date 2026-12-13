from django.contrib.auth.models import User
from rest_framework import serializers

from NearBeach.serializers.user.user_serializer import UserSerializer


class UserField(serializers.PrimaryKeyRelatedField):
    """Writes a user as an id (active users only), reads it back as the full user"""

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("queryset", User.objects.filter(is_active=True))
        super().__init__(**kwargs)

    def use_pk_only_optimization(self) -> bool:
        return False

    def to_representation(self, value):
        return UserSerializer(value).data
