"""Serializers for administering the statuses of projects, tasks, requirements and requirement items"""
from typing import Any, Dict, cast

from django.db import models
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from NearBeach.serializers.enum_serializer import EnumField
from NearBeach.utils.enums.status_enums import ObjectHigherOrderStatus
from NearBeach.utils.django_models import model_meta


class ObjectStatusAdminSerializer(serializers.Serializer):
    """
    One status. The four status tables have the same shape, so one serializer serves them all - the service passes
    the table in `context["model"]` (and the status being edited in `context["instance"]`).
    """
    id = serializers.IntegerField(read_only=True)
    status = serializers.CharField(required=True, max_length=100)
    higher_order_status = EnumField(enum=ObjectHigherOrderStatus, required=False)
    sort_order = serializers.IntegerField(read_only=True)
    # How many live objects are in the status - the service annotates it
    object_count = serializers.IntegerField(read_only=True)

    def get_fields(self) -> Dict[str, Any]:
        fields = super().get_fields()

        # The tables do not all allow the same length (requirements allow 50)
        model = self.context.get("model")
        if model is not None:
            fields["status"] = serializers.CharField(max_length=cast("models.Field[Any, Any]", model_meta(model).get_field("status")).max_length)

        return fields

    def validate_status(self, value: str) -> str:
        """Names are how people pick a status, so two live ones can not share one"""
        value = value.strip()
        if value == "":
            raise serializers.ValidationError(_("This field may not be blank."))

        duplicates = self.context["model"].objects.filter(is_deleted=False, status__iexact=value)
        instance = self.context.get("instance")
        if instance is not None:
            duplicates = duplicates.exclude(pk=instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(_("There is a status with this name already."))

        return value

    def to_representation(self, instance: Any) -> Dict[str, Any]:
        data = super().to_representation(instance)
        data["status"] = instance.status
        data["sort_order"] = instance.sort_order
        data["object_count"] = getattr(instance, "object_count", 0)

        return data


class ObjectStatusResortSerializer(serializers.Serializer):
    """Every status id, in the order they should now be in"""
    order = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
