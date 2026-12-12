"""Serializers for the administration Notification object"""
from typing import Any, Dict

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from NearBeach.models.misc.misc import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """Full notification - used by the administration endpoints"""
    id = serializers.IntegerField(read_only=True)
    header = serializers.CharField(required=True, max_length=255)
    message = serializers.CharField(required=True)

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        """The end can not come before the start - on a partial update, fall back to the stored dates"""
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))

        if start_date is not None and end_date is not None and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": _("The end date can not be before the start date.")}
            )

        return attrs

    class Meta:
        model = Notification
        fields = ["id", "header", "message", "start_date", "end_date", "location"]


class ActiveNotificationSerializer(serializers.ModelSerializer):
    """The minimum shown to users on the dashboard and login screen"""

    class Meta:
        model = Notification
        fields = ["id", "header", "message"]
        read_only_fields = fields
